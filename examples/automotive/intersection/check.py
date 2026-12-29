# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the signalized crossing study and export measured, synchronized traces."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal
import importlib.util
import json
import math
from pathlib import Path
from statistics import median
import struct
import subprocess
import tempfile

from Cryptodome.Signature import eddsa

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("acf", HERE.parent / "acf/check.py")
acf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acf)
require = acf.require
PS, MS = acf.PS, acf.PS // 1000
SINGLE = """Urban Unbraked Onboard ClearRoad Repeat FirstOnly Signed Restart SlowCpu RenewLost
ValidityGap Dual ObserverOnly Agreement Corrupt ExpiredCertificate WrongStation Queued SignedDual SingleVote Bias
Drift Outage Margin Periodic Mode2 Contended Separated Traffic Congested Unregulated""".split()
PAIRED = ("Sensor", "Cautious", "SensorClear", "CautiousClear")
RUNS = [(c, 0) for c in SINGLE] + [(c, seed) for seed in range(6) for c in PAIRED]


def simulate(root, mode, run):
    case, seed = run
    folder = root / f"{case}-{seed}"
    folder.mkdir()
    with (folder / "run.log").open("w") as stream:
        subprocess.run(["rodas", "--" + mode, "-u", "Cmdenv", "-c", case, "-r", str(seed),
                        "--result-dir=" + str(folder)], cwd=HERE, stdout=stream, stderr=subprocess.STDOUT, check=True)
    print(folder.name, flush=True)


DESCRIPTIONS = {
    "Repeat": "A second walker reaches the crossing as the car pulls away from its first stop.",
    "FirstOnly": "Only the first command is sent. Its fixed lifetime allows the car to restart.",
    "Urban": "The car keeps braking while roadside reports place the walker in its path.",
    "Unbraked": "The car receives no usable observations and follows the original route.",
    "Onboard": "The van blocks the car’s sensor during the approach. Radio reports are ignored.",
    "ClearRoad": "The walker arrives long after the car has passed.",
    "Restart": "A processor interruption aborts verification. A fresh command follows after restart.",
    "Signed": "Each roadside report carries a test certificate and signature.",
    "Corrupt": "Invalid signatures leave the car dependent on its own sensor.",
    "SignedDual": "Two reporting stations share a verifier that takes 2 ms per report.",
    "Queued": "Two observers compete for a verifier that takes 320 ms per report.",
    "Agreement": "The car needs two consistent sources to start an intervention.",
    "Bias": "The roadside station reports its position 0.7 m too far north.",
    "Margin": "An extra 0.5 m of travel uncertainty changes the prediction under the same bias.",
    "Contended": "The roadside and moving stations select the same sidelink resource.",
    "Separated": "The moving station uses a separate sidelink subchannel.",
    "Congested": "Background stations send awareness messages and a burst of repeated warnings.",
}


def read_run(folder, case, seed):
    log = (folder / "run.log").read_text()
    require("Simulation time limit reached -- at t=16s" in log and "<!> Error" not in log, log[-800:])
    for ext in ("sca", "vec"):
        path, = folder.glob("*." + ext)
        with path.open() as stream:
            header = [next(stream).strip() for _ in range(24)]
        run_id, = [s[4:] for s in header if s.startswith("run ")]
        require("Assigned runID=" + run_id + "\n" in log and f"attr configname {case}" in header and
                f"attr seedset {seed}" in header and f"attr runnumber {seed}" in header, folder)
    return log, acf.events(path)


def observe(log, case):
    positions, signals, detections, reports, encoded, signed = {}, {}, [], [], [], []
    for line in log.splitlines():
        if line.count("|") != 2 or not line[0].isdigit():
            continue
        time, module, message = line.split("|")
        t = int(Decimal(time) * PS)
        f = message.split()
        if message.startswith(("SUMO sample ", "SUMO person sample ")):
            name, start = (f[3], 5) if f[1] == "person" else (f[2], 3)
            frame = positions.setdefault(t, {})
            require(name not in frame, line)
            frame[name] = list(map(float, f[start:start + 4]))
        elif message.startswith("SUMO signal centre "):
            require(t not in signals, line)
            signals[t] = f[3]
        elif module.endswith(".car.perception") and message.startswith("Accepted ") and f[1] != "102":
            reports.append((t, int(f[1]), int(Decimal(f[3]) * PS)))
        elif module.endswith(".roadside.perception") and message.startswith(("Sensor ", "Detection ")):
            detections.append((t, message))
        elif message.startswith("Encoded "):
            encoded.append((t, bytes.fromhex(f[1])))
        elif message.startswith("SignedCPM "):
            signed.append((t, bytes.fromhex(f[1])))

    grid = list(range(20 * MS, 16 * PS + 1, 20 * MS))
    require(list(positions) == list(signals) == grid, case)
    require(list(dict.fromkeys(signals.values())) == ["rGrG", "ryry", "GrGr"], case)
    actors = {"car", "van", "observer", "cyclistSouth", "cyclistNorth", "crossTraffic", "walker"}
    walkers = {"walker": 43 if case in ("ClearRoad", "SensorClear", "CautiousClear") else 51.4}
    if case in ("Repeat", "FirstOnly"):
        actors.add("walker2")
        walkers["walker2"] = 46.36
    gaps = {name: math.inf for name in walkers}
    samples = []
    for t, frame in positions.items():
        require(set(frame) == actors, (case, t, frame.keys()))
        x, y, heading, speed = frame["car"]
        require(heading == 90 and y == 58.4 and 0 <= speed <= 10, (case, t, frame["car"]))
        for name, origin in walkers.items():
            px, py = frame[name][:2]
            require(px == 55 and abs(py - origin - 1.4 * t / PS) < 1e-6, (case, t, name))
            gap = math.hypot(max(x - 4.5 - px, px - x, 0), max(abs(py - y) - 0.9, 0)) - 0.3
            gaps[name] = min(gaps[name], gap)
        samples.append([t / PS, frame, signals[t]])
    return samples, gaps, detections, reports, encoded, signed


def timeline(case, samples, gap, reports, v):
    events = [[t / PS, "report", station, measured / PS] for t, station, measured in reports]
    events.extend([measured / PS, "sense", station] for _, station, measured in reports)
    for station, sender in [(100, "roadside"), (101, "observer")]:
        events.extend([t / PS, "send", station] for t, _ in v[sender + ".perception.submitted"])
    active = False
    for t, level in v["car.perception.risk"]:
        events.append([t / PS, "renew" if active and level else "risk", int(level)])
        active = bool(level)
    for key, signal in (("serial", "source.app[0].brakeCommandSerial"), ("accept", "sink.brakeSerial"),
                        ("brake", "sink.brakeApplied"), ("release", "sink.brakeReleased"),
                        ("abort", "verify.cpu.ecuAborted"), ("trust", "car.perception.verified")):
        events.extend([t / PS, key, int(n)] for t, n in v[signal])
    order = ["sense", "send", "trust", "report", "risk", "renew", "serial", "abort", "accept", "brake", "release"]
    events.sort(key=lambda e: (e[0], order.index(e[1])))
    return dict(name=case, description=DESCRIPTIONS.get(case, case), samples=samples, events=events,
                clearance=round(gap, 6), overlap=gap <= 0)


def write_replay(root, cases):
    data = {"cases": cases}
    (root / "data.js").write_text("window.INTERSECTION=" + json.dumps(data, separators=(",", ":")) + ";\n")


def verify_envelopes(case, encoded, signed, reports, v):
    decisions = v["car.perception.verified"]
    drops = v["car.perception.verificationDropped"]
    negative = case in ("Corrupt", "WrongStation", "ExpiredCertificate")
    if not negative and case not in ("Signed", "SignedDual", "Queued"):
        require(not signed and not decisions and not drops, case)
        return
    root = bytes.fromhex((HERE / "credentials/root.pub").read_text())
    issuer = eddsa.new(eddsa.import_public_key(root), "rfc8032")
    require(len(encoded) == len(signed) == (60 if case in ("Queued", "SignedDual") else 30), case)
    for (generated, payload), (sent, envelope) in zip(encoded, signed):
        require(generated == sent and envelope[120:-64] == payload, case)
        magic, identity, start, end, key = struct.unpack(">4sIQQ32s", envelope[:56])
        issuer.verify(envelope[:56], envelope[56:120])
        require(magic == b"RCP1" and (identity == int.from_bytes(payload[2:6], "big")) ==
                (case != "WrongStation"), case)
        require((start <= sent // MS < end) == (case != "ExpiredCertificate"), case)
        try:
            eddsa.new(eddsa.import_public_key(key), "rfc8032").verify(envelope[:-64], envelope[-64:])
            valid = True
        except ValueError:
            valid = False
        require(valid == (case != "Corrupt"), case)
    require(len(decisions) + len(drops) == len(signed) and bool(drops) == (case == "Queued"), case)
    require(all(result == int(not negative) for _, result in decisions), case)
    if negative:
        require(not reports, case)
    else:
        verified = {time for time, _ in decisions}
        require(reports and all(t in verified for t, _, _ in reports), case)
        if case == "Queued":
            require(len(reports) < len(decisions) and
                    all(b[0] - a[0] >= 320 * MS for a, b in zip(decisions, decisions[1:])), case)
        else:
            require(len(reports) == len(signed) and all(t - measured >= 3 * MS for t, _, measured in reports), case)


def check_commands(folder, case, v):
    risk = v["car.perception.risk"]
    issued = v["source.app[0].brakeCommandSerial"]
    delivered = v["sink.brakeSerial"]
    target = risk[:1] if case == "FirstOnly" else risk
    require(all(level in (0, 1) for _, level in risk) and not v["car.perception.brake"], case)
    require(issued == [(t, i) for i, (t, _) in enumerate(target, 1)], (case, issued))
    expected = []
    for i, (t, level) in enumerate(target, 1):
        if i == 1 and case == "RenewLost":
            continue
        lifetime = {"FirstOnly": 3050, "ValidityGap": 150}.get(case, 700)
        expected.append(struct.pack(">BIHB", i, t // MS, lifetime if level else 0, 45 if level else 128))
    source = acf.capture(folder / "can.pcap", 227)
    require(source == acf.capture(folder / "target.pcap", 227) and
            [frame[8:16] for frame in source] == expected, (case, "snapshot sequence"))
    accepted = issued[1:] if case in ("Restart", "RenewLost") else issued
    require([n for _, n in delivered] == [n for _, n in accepted] and
            v["sink.authenticationResult"] == [(t, 0) for t, _ in delivered], (case, delivered))
    delays = [t - start for (t, _), (start, _) in zip(delivered, accepted)]
    require(all(d > 0 and (d > 2 * MS) == (case in ("Restart", "SlowCpu")) for d in delays), (case, delays))
    if case == "Restart":
        require(v["verify.cpu.ecuAborted"] == [(3041 * MS, 1)] and
                3243 * MS < delivered[0][0] < 3244 * MS and delivered[0][1] == 2, case)
    else:
        require(not v["verify.cpu.ecuAborted"], case)
    if case in ("Repeat", "Urban", "Restart", "RenewLost", "SlowCpu", "ValidityGap"):
        first = [(t * MS, 1) for t in range(3040, 6080, 200)] + [(6080 * MS, 0)]
        second = [(t * MS, 1) for t in range(6620, 9680, 200)] + [(9680 * MS, 0)]
        require(risk == (first + second if case == "Repeat" else first), (case, risk))
        if case == "ValidityGap":
            require(not v["sink.brakeApplied"] and not v["sink.brakeReleased"], case)
        else:
            starts = [delivered[0][0]] + ([delivered[len(first)][0]] if case == "Repeat" else [])
            require(v["sink.brakeApplied"] == [(t + 200 * MS, 1) for t in starts], case)
            require(v["sink.brakeReleased"] == [(t, 1) for t, i in delivered if not risk[int(i) - 1][1]], case)
    return len(issued), len(issued) - len(delivered), delays


def inspect(root, run):
    case, seed = run
    folder = root / f"{case}-{seed}"
    log, v = read_run(folder, case, seed)
    samples, gaps, detections, reports, encoded, signed = observe(log, case)
    gap = min(gaps.values())
    require(all(0 <= t - measured <= 500 * MS for t, _, measured in reports), case)
    verify_envelopes(case, encoded, signed, reports, v)
    count, missing, delays = check_commands(folder, case, v)
    braking = v["sink.brakeApplied"]
    risk = v["car.perception.risk"]
    require(len(braking) == len(v["sink.brakeReleased"]), case)
    response = next((t for t, actors, _ in samples if actors["car"][3] < 10), None)
    if braking:
        require(response and braking[0][0] < response * PS <= braking[0][0] + 40 * MS, case)
    else:
        require(all(abs(actors["car"][0] - (5 + 10 * (t - 0.02))) < 0.001 for t, actors, _ in samples), case)
    if case in ("Unbraked", "ClearRoad"):
        require(not risk and (gap <= 0) == (case == "Unbraked"), case)
    if case == "Repeat":
        require(min(gaps.values()) > 3 and
                all(samples[i - 1][1]["car"][3] == 0 for i in (300, 400)) and samples[330][1]["car"][3] > 0, case)
    if case == "FirstOnly":
        require(len(braking) == 1 and gaps["walker"] > 3 and gaps["walker2"] <= 0, case)
    if case in ("Urban", "Signed", "Restart", "RenewLost", "SignedDual", "Margin", "Agreement"):
        require(braking and gap > 0, case)
    if case in ("Bias", "Drift"):
        require(gap <= 0, case)
    if case in ("Queued", "Outage", "Congested", "Unregulated"):
        require(risk[0][1] == 1 and 3040 * MS <= risk[0][0] < 3100 * MS and
                risk[1] == (3120 * MS, 0) and braking[0][0] > 4900 * MS and gap <= 0, case)
    if case in ("Corrupt", "WrongStation", "ExpiredCertificate", "Onboard", "SingleVote", "Contended"):
        require(risk[0] == (4700 * MS, 1) and gap <= 0, case)
    if case in ("Mode2", "Contended", "Separated"):
        collision = case == "Contended"
        require([value for _, value in v["pool.outcome"]] == [int(collision)] * 149 and
                len(reports) == (0 if collision else 149) and (gap <= 0) == collision, case)
    busy = v["car.wlan.localBusyRatio.localChannelBusyRatio"]
    require(len(busy) == 160 and all(0 <= q <= 1 for _, q in busy), case)
    # On a conflict course the unbraked front would reach 54.7 m at
    # 0.02 + (54.7 - 5) / 10 = 4.99 s. Never extrapolate the clear route.
    conflict = case not in ("ClearRoad", "SensorClear", "CautiousClear")
    lead = round(4.99 - braking[0][0] / PS, 6) if conflict and braking else ""
    ages = [(time - measured) / MS for time, _, measured in reports]
    intervals = [(b[0] - a[0]) / PS for a, b in zip(reports, reports[1:])]
    row = dict(case=case, seed=seed, reports=len(reports), verification_checks=len(v["car.perception.verified"]),
               trusted=int(sum(result for _, result in v["car.perception.verified"])),
               queue_drops=len(v["car.perception.verificationDropped"]), peak_busy=max(q for _, q in busy),
               median_age_ms=round(median(ages), 6) if ages else "",
               max_gap_s=round(max(intervals), 6) if intervals else "",
               max_delivery_ms=round(max(delays) / MS, 9) if delays else "",
               lead_at_first_brake_s=lead,
               risk_s=risk[0][0] / PS if risk else "", commands=count, missing=missing,
               late=sum(d > 2 * MS for d in delays),
               interventions=len(braking), first_brake_s=braking[0][0] / PS if braking else "",
               response_s=response if response else "", clearance_m=round(gap, 6), contact=gap <= 0)
    replay = timeline(case, samples, gap, reports, v) if case in DESCRIPTIONS else None
    return row, replay, detections, encoded


def summarize(root):
    results = {run: inspect(root, run) for run in RUNS}
    for seed in range(6):
        for left, right in (("Sensor", "Cautious"), ("SensorClear", "CautiousClear")):
            controls = results[left, seed][2:]
            require(controls[0] and controls[1] and controls == results[right, seed][2:], (left, seed))
    require(results["Periodic", 0][3] == results["Mode2", 0][3] and
            len(results["Periodic", 0][3]) == 149, "paired radio payloads")
    require(results["Traffic", 0][0]["peak_busy"] < results["Congested", 0][0]["peak_busy"] <
            results["Unregulated", 0][0]["peak_busy"], "channel load")
    with (root / "comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, results["Urban", 0][0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result[0] for result in results.values())
    write_replay(root, [results[case, 0][1] for case in DESCRIPTIONS])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    output = HERE.parents[2] / "out"
    output.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="intersection-", dir=output))
    print(root, flush=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda run: simulate(root, args.mode, run), RUNS))
    summarize(root)
    print(f"Passed {len(RUNS)} runs", flush=True)


if __name__ == "__main__":
    main()
