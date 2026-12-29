# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare the crossing policies against captured SUMO states and independent CPM decoding."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from check_cpm import clean, compile_text, PycrateGenerator, require

HERE = Path(__file__).resolve().parent
SEGMENTS = "Segment Lost Duplicate Before AtLimit Expired Reordered".split()
CASES = ("Multi Ordered Reverse MovingOnly Separate Freshest LocalMulti RoadsideMulti ObserverMulti "
         "HiddenMulti Obstructed Parallel LateMulti Brake FineMulti FineBrake Narrow SlowSensor "
         "Radio Loaded Unregulated").split() + SEGMENTS
RUNS = [(case, 0) for case in CASES] + [("Noise", i) for i in range(18)]
STATION = {"roadside": 100, "observer": 101, "car": 102}
CLASSES = {"bike": ("vruSubClass", ("bicyclistAndLightVruVehicle", "bicyclist")),
           "parked": ("vehicleSubClass", 5)}
WALKER = ("vruSubClass", ("pedestrian", "ordinary-pedestrian"))


def vectors(folder, case, run):
    scalar, = folder.glob("*.sca")
    metadata = scalar.read_text()
    identity, = [line[4:] for line in metadata.splitlines() if line.startswith("run ")]
    log = (folder / "run.log").read_text()
    require(identity.startswith(f"{case}-{run}-") and f"Assigned runID={identity}" in log
            and "Simulation time limit reached -- at t=12s" in log and "<!> Error" not in log, folder)
    data, columns = {}, {}
    vector_id = None
    attrs = {line.split()[1]: line.split()[2] for line in metadata.splitlines() if line.startswith("attr ")}
    require(attrs["seedset"] == str(run % 2) and attrs["runnumber"] == str(run), "seed or run")
    if case == "Noise":
        require(f'itervar sigma {("0m", "0.25m", "1m")[run // 6]}\n' in metadata and
                f'itervar miss {("0", "0.1", "0.3")[run // 2 % 3]}\n' in metadata, "noise level")
    with scalar.with_suffix(".vec").open() as stream:
        for line in stream:
            if line.startswith("run "):
                vector_id = line.strip()[4:]
            if line.startswith("vector "):
                _, index, module, signal, layout = line.split()
                if module.endswith(".wlan.radio") and signal == "transmissionState:vector":
                    columns[index] = data.setdefault("radio", [])
                if module == "PedestrianCrossing.car.perception" or module.endswith(".car.wlan.localBusyRatio"):
                    require(layout == "ETV", line)
                    data[signal.split(":")[0]] = columns[index] = []
            elif line[0].isdigit():
                index, _, t, value = line.split()
                if index in columns:
                    columns[index].append((Decimal(t), float(value)))
    require(vector_id == identity, "vector run ID")
    return log, data


def decode(decoder, raw, source, t, total, origin, states):
    decoder.from_uper(raw)
    require(decoder.to_uper() == raw, "independent UPER round trip")
    data = decoder.get_val()
    require(data["header"] == dict(protocolVersion=2, messageId=14, stationId=source), "CPM header")
    payload = data["payload"]
    management = payload["managementContainer"]
    require(management["referenceTime"] == 710000001234 + t * 1000, "generation time")
    ref = management["referencePosition"]
    require(abs(ref["longitude"] * .01113195 - origin[0]) < .02 and
            abs(ref["latitude"] * .01105743 - origin[1]) < .02, "reference position")
    segment = management.get("segmentationInfo", {"thisMsgNo": 1, "totalMsgNo": 1})
    container = payload["cpmContainers"][-1]["containerData"][1]
    require(container["numberOfPerceivedObjects"] == total, "local map count")
    names = []
    for obj in container["perceivedObjects"]:
        name, (x, y, heading, speed) = states[obj["objectId"]]
        names.append(name)
        kind, = obj["classification"]
        require(kind["objectClass"] == CLASSES.get(name, WALKER), "classification")
        require(obj["measurementDeltaTime"] == (-1 if source == 100 else -3), "measurement delta")
        for i, axis in enumerate(("xCoordinate", "yCoordinate")):
            require(abs(obj["position"][axis]["value"] - 100 * ((x, y)[i] - origin[i])) <= .51,
                    (name, "position"))
        polar = obj["velocity"][1]
        angle = polar["velocityDirection"]["value"]
        require(abs(polar["velocityMagnitude"]["speedValue"] - 100 * speed) <= .51
                and abs(math.remainder(angle - (90 - heading) * 10, 3600)) <= .51, (name, "velocity"))
    return segment, names


def inspect(root, case, run, decoder):
    folder = root / f"{case}-{run}"
    log, v = vectors(folder, case, run)
    people, cars, observed, labels, accepted = {}, {}, defaultdict(dict), {}, {}
    packets, deliveries, attempts, estimates = [], [], [], []
    received, snapshots = [], []
    residuals = {}
    last_key = None
    for line in log.splitlines():
        if "|PedestrianCrossing." not in line:
            continue
        stamp, module, text = line.split("|", 2)
        t = Decimal(stamp)
        fields = text.split()
        if text.startswith("SUMO person sample "):
            people[t, fields[3]] = tuple(map(float, fields[5:9]))
        elif text.startswith("SUMO sample "):
            cars[t, fields[2]] = tuple(map(float, fields[3:7]))
        elif module.endswith(".perception"):
            source = STATION[module.split(".")[1]]
            if fields[0] == "Sensor":
                attempts.append((t, source, fields[1], int(fields[2]), int(fields[3])))
            elif fields[0] == "Detection":
                name, ident = fields[1], int(fields[2])
                require(labels.setdefault((source, ident), name) == name, "early ID reuse")
                observed[t, source][ident] = name
                if case == "Noise":
                    for axis in (0, 1):
                        truth = people[t, name][axis]
                        residuals[t, source, name, axis] = int(fields[3 + axis]) - 100 * truth
            elif fields[0] == "Encoded":
                raw = bytes.fromhex(fields[1])
                packets.append((t, source, raw))
            elif fields[0] == "Accepted":
                key = int(fields[1]), int(fields[2])
                measured = Decimal(fields[3])
                require(key[1] in observed[measured, key[0]] and 0 <= t - measured <= Decimal(".5"),
                        (case, "unknown or stale", line))
                require(key not in accepted or measured > accepted[key], "repeated measurement")
                accepted[key] = measured
                if key[0] != 102:
                    deliveries.append((t, labels[key]))
                    received.append((t, key[1]))
            elif fields[0] == "Estimate":
                keys = [tuple(map(int, member.split("/"))) for member in fields[3:]]
                require(all(0 <= t - accepted[k] <= Decimal(".5") for k in keys), "stale estimate")
                require(len(set(k[0] for k in keys)) == len(keys), "same-station merge")
                members = tuple(labels[k] for k in keys)
                estimates.append((t, int(fields[1]), members))
                # Estimates for one decision are emitted in key order. Mark
                # each new batch even if two packets arrive at the same time.
                if last_key is None or t != last_key[0] or keys[0] <= last_key[1]:
                    snapshots.append([])
                snapshots[-1].append(set(members))
                last_key = t, keys[0]

    require(received == v["received"], "receiver IDs and times")
    require(sum(a[4] for a in attempts) == sum(map(len, observed.values())), "detection accounting")
    names = []
    if case in SEGMENTS or case in ("Ordered", "Reverse", "MovingOnly"):
        require(len(packets) == (3 if case in SEGMENTS else 18), (case, "packet count"))
        for index, (t, source, raw) in enumerate(packets):
            measured = t - Decimal(".003" if source == 101 else ".001")
            origin = cars[measured, "observer"] if source == 101 else (58, 50)
            scripted = {"bike": (32 + 2 * float(measured), 72, 90, 2), "parked": (40, 76, 90, 0)}
            states = {ident: (name, scripted[name] if name in scripted else people[measured, name])
                      for ident, name in observed[measured, source].items()}
            total = 2 if case in ("Ordered", "Reverse") else 4
            seg, actors = decode(decoder, raw, source, t, total, origin, states)
            names.append(actors)
            if case in SEGMENTS:
                require(source == 100 and t == Decimal("4.101") and len(raw) <= 80 and
                        seg == dict(thisMsgNo=index + 1, totalMsgNo=3), "segment envelope")
            else:
                require(source == (101 if case == "MovingOnly" else 100), "sender")
                require(measured == Decimal(".1") + index * Decimal(".5") and seg["totalMsgNo"] == 1, "refresh")
                expected = ["parallel", "walker"]
                if case == "MovingOnly":
                    expected.append("bike")
                    if index % 2 == 0:
                        expected.append("parked")
                require(sorted(actors) == sorted(expected), (case, index, actors))
    if case in ("Ordered", "Reverse", "MovingOnly"):
        expected = [(t + Decimal(".001"), name) for (t, _, _), actors in zip(packets, names) for name in actors]
        require(deliveries == expected, "fixed delivery sequence")
    if case in SEGMENTS:
        require(names == [["parallel"], ["bike", "walker"], ["parked"]], "segment partition")
        second = {"AtLimit": "4.6", "Before": "4.599999", "Reordered": "4.103"}.get(case, "4.102")
        expected = [(Decimal("4.104" if case == "Reordered" else "4.102"), "parallel"),
                    (Decimal("4.102"), "parked")]
        if case not in ("Lost", "Expired"):
            expected.extend((Decimal(second), name) for name in ("bike", "walker"))
        require(sorted(deliveries) == sorted(expected), (case, deliveries))
    risks = v["risk"]
    require(len(risks) <= 1 and all(x == 1 for _, x in risks), "single warning")
    candidates = [(t, members) for t, risk, members in estimates if risk]
    require(risks == ([(candidates[0][0], 1)] if candidates else []), "first conflict")
    if case != "Noise":
        silent = case in ("Lost", "Expired", "Parallel", "LateMulti", "HiddenMulti", "LocalMulti", "Obstructed")
        require(bool(risks) != silent, (case, risks))
        require(all(set(members) == {"walker"} for _, members in candidates), "wrong conflict")
    if case in SEGMENTS and risks:
        require(risks[0][0] == Decimal(second), "segment warning time")
    if case in ("Multi", "Freshest", "Separate"):
        require(any(len(m) > 1 for _, _, m in estimates) == (case != "Separate"), "association")
    brake = case in ("Brake", "FineBrake")
    require(v["brake"] == ([(risks[0][0], 1), (risks[0][0] + 2, 0)] if brake else []), "stop interval")
    require(v["usableSources"][-1] == (12, 0), "expiry")
    if case == "HiddenMulti":
        require(attempts and not packets and not observed, "blocked from start")
    if case == "Obstructed":
        require(observed and all(t < Decimal(".5") for t, _ in observed)
                and all(n == 0 for t, n in v["usableSources"] if t >= 1), "mid-run block")
    busy = v["localChannelBusyRatio"]
    require(len(busy) == 120 and all(0 <= x <= 1 for _, x in busy), "channel windows")
    car = {t: state for (t, actor), state in cars.items() if actor == "car"}
    require(len(car) == (240 if case.startswith("Fine") else 120), "car sample count")
    distances, crossing = [], None
    for t, (x, y, heading, _) in car.items():
        if (t, "walker") not in people:
            continue
        px, py, _, _ = people[t, "walker"]
        require(abs(heading - 90) < .01, "eastbound footprint")
        # Front-centre position, 4.5 x 1.8 m rectangle and 0.3 m walker radius.
        distances.append(math.hypot(max(x - 4.5 - px, px - x, 0), max(abs(py - y) - .9, 0)) - .3)
        if crossing is None and py >= 58.4:
            crossing = t
    warning = risks[0][0] if risks else None
    lead = crossing - warning if crossing is not None and warning is not None else None
    # The window is a scenario score relative to lane entry, not a collision label.
    within = lead is not None and 0 <= lead <= 3 and set(candidates[0][1]) == {"walker"}
    summary = dict(case=case, run=run, attempts=len(attempts), visible=sum(a[3] for a in attempts),
                   detections=sum(a[4] for a in attempts), segments=len(packets), accepted=len(deliveries),
                   transmissions=sum(x == 2 for _, x in v["radio"]),
                   busy=sum(x for _, x in busy) / len(busy), warning_s=warning,
                   lead_s=lead, in_window=within, outside_window=warning is not None and not within,
                   duplicate_decisions=sum(sum(map(len, groups)) > len(set.union(*groups)) for groups in snapshots),
                   walker_at_lane_s=crossing, clearance_m=max(0, min(distances)) if distances else None,
                   overlap=any(d < 0 for d in distances) if distances else None, false_merges=sum(len(set(m)) > 1 for _, _, m in estimates),
                   first_speed_change_s=None)
    return summary, names, attempts, packets, car, residuals


def compare(root, decoder):
    results = {(case, i): inspect(root, case, i, decoder) for case, i in RUNS}
    base = {case: results[case, 0] for case in CASES}
    rows = {case: item[0] for case, item in base.items()}
    require(base["Reverse"][1] == [names[::-1] for names in base["Ordered"][1]], "wire permutation")
    require(rows["Ordered"]["warning_s"] == rows["Reverse"]["warning_s"] == Decimal("4.102"), "order effect")
    require(rows["Separate"]["duplicate_decisions"] > rows["Multi"]["duplicate_decisions"], "duplicate estimates")
    for case in SEGMENTS:
        require(base[case][3] == base["Segment"][3], "changed fault input")
    for case in ("Loaded", "Unregulated"):
        require(base[case][3] == base["Radio"][3], "changed radio input")
        require(rows[case]["transmissions"] > rows["Radio"]["transmissions"] > 0
                and rows[case]["busy"] > rows["Radio"]["busy"] > 0, "background traffic")
    require(rows["Narrow"]["visible"] < rows["Multi"]["visible"], "field of view")
    require(rows["LocalMulti"]["accepted"] == 0 and rows["Multi"]["accepted"] > 0, "sources")
    for case in ("Multi", "FineMulti"):
        brake = "Brake" if case == "Multi" else "FineBrake"
        original, stopped = base[case][4], base[brake][4]
        require(original.keys() == stopped.keys() and rows[case]["warning_s"] == rows[brake]["warning_s"],
                "paired trajectory grid")
        changed = next(t for t in sorted(original) if original[t][3] != stopped[t][3])
        require(changed > rows[brake]["warning_s"] and stopped[changed][3] < original[changed][3], "braking response")
        rows[brake]["first_speed_change_s"] = changed
    for i in range(18):
        row, _, attempts, packets, car, errors = results["Noise", i]
        # Identical draws at 0.25 and 1 m should scale by four, allowing
        # 0.5 cm rounding in each of the two integer observations.
        require(errors, "missing position samples")
        if i < 6:
            require(max(map(abs, errors.values())) <= .51, "ideal position")
        elif i < 12:
            large = results["Noise", i + 6][5]
            require(large.keys() == errors.keys() and max(map(abs, errors.values())) > 1 and
                    all(abs(large[k] - 4 * x) <= 2.51 for k, x in errors.items()), "paired position errors")
        require(car == base["Multi"][4], "open-loop car")
        require(attempts == results["Noise", i % 6][2], "miss draws differ across position errors")
        if i % 6 < 2:
            require(row["visible"] == row["detections"], "ideal detection")
        else:
            require(0 < row["detections"] < row["visible"], "miss control")
        if i == 0:
            require(packets == base["Multi"][3] and row["warning_s"] == rows["Multi"]["warning_s"], "ideal replay")
    with (root / "comparison.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows["Multi"].keys())
        writer.writeheader()
        writer.writerows(item[0] for item in results.values())
    print(f"Verified {len(results)} crossing runs in {root}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("standards", type=Path)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    base = HERE.parents[2] / "out"
    base.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="crossing-", dir=base))
    print(root, flush=True)
    files = [args.standards / "ETSI-ITS-CDD-v2.1.1.asn", *sorted(args.standards.glob("CPM-*-v2.1.1.asn"))]
    compile_text([clean(p.read_text(encoding="latin-1")) for p in files])
    PycrateGenerator(str(root / "crossing_schema.py"))
    sys.path.insert(0, str(root))
    from crossing_schema import CPM_PDU_Descriptions

    def simulate(item):
        case, index = item
        folder = root / f"{case}-{index}"
        folder.mkdir()
        with (folder / "run.log").open("w") as log:
            subprocess.run(["rodas", "--" + args.mode, "-u", "Cmdenv", "-f", "multi.ini", "-c", case,
                            "-r", str(index), "--result-dir=" + str(folder)], cwd=HERE, stdout=log,
                           stderr=subprocess.STDOUT, check=True)

    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(simulate, RUNS))
    compare(root, CPM_PDU_Descriptions.CollectivePerceptionMessage)


if __name__ == "__main__":
    main()
