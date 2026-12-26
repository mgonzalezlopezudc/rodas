# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the Salzburg comparisons with fresh results and optionally refresh the player."""

import argparse
import csv
import json
import math
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = ("Recorded", "Unwarned", "Direct", "Onboard", "Delayed", "RadioLoss", "Outage")
RIDER_CASES = ("D2D", "D2D200", "D2D500", "D2DStale", "D2DLoss", "D2DBusy", "Cooperative", "Fallback")
REPORTS = ["reportSubmitted", "reportReceived", "reportAge", "objectId", "objectSpeed",
           "crossingRisk", "staleReport", "turningEta", "throughEta", "camTransmitted"]
STAGES = {
    "detect": ("detector", "riskDetected"),
    "send": ("roadside.denm", "denmSubmitted"),
    "receive": ("car.denm", "denmReceived"),
    "direct": ("car.response", "hazardReactionTriggered"),
    "can": ("onboard.source.app[0]", "brakeCommand"),
    "forward": ("onboard.gateway.host", "gatewayForwarded"),
    "drop": ("onboard.gateway.host", "gatewayOutageDropped"),
    "brake": ("onboard.peer[1].host", "brakeApplied"),
}
MOTION = ["turningDistance", "throughDistance", "turningSpeed", "throughSpeed"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def simulate(folder, case, *overrides):
    folder.mkdir()
    with (folder / "run.log").open("w") as log:
        subprocess.run(["rodas", "--release", "-u", "Cmdenv", "-c", case, "-r", "0",
                        "--result-dir=" + str(folder), *overrides], cwd=HERE, stdout=log, check=True)
    log = (folder / "run.log").read_text()
    vec = folder / f"{case}-#0.vec"
    scalar = vec.with_suffix(".sca").read_text().splitlines()
    run, = [line[4:] for line in scalar if line.startswith("run ")]
    require(run.startswith(case + "-0-") and f"Assigned runID={run}\n" in log and
            "Simulation time limit reached -- at t=7.051s" in log, f"{case}: incomplete or mismatched run")
    names = MOTION + ["east", "north"] + [name for _, name in STAGES.values()]
    if case in RIDER_CASES:
        names += REPORTS
    query = "type =~ vector AND (" + " OR ".join(f'name =~ "{n}:vector*"' for n in names) + ")"
    output = folder / "vectors.csv"
    subprocess.run(["opp_scavetool", "export", "-F", "CSV-R", "-f", query, "-o", output, vec], check=True)
    vectors = {}
    with output.open() as stream:
        for row in csv.DictReader(stream):
            if row["type"] != "vector":
                continue
            key = row["module"].removeprefix("Salzburg."), row["name"].split(":")[0]
            require(row["run"] == run and key not in vectors, f"{case}: mixed or duplicate vector {key}")
            times, values = (map(float, row[field].split()) for field in ("vectime", "vecvalue"))
            vectors[key] = list(zip(times, values, strict=True))
    counted = {"reportSubmitted", "reportReceived", "crossingRisk", "staleReport", "camTransmitted"}
    for module, name in vectors:
        if (module, name) in STAGES.values() or name in counted:
            prefix = f"scalar Salzburg.{module} {name}:count "
            count, = [int(s[len(prefix):]) for s in scalar if s.startswith(prefix)]
            require(count == len(vectors[module, name]), f"{case}: {name} count differs from vector")
    return vectors


def recorded(data, vectors):
    for name in ("car", "rider"):
        samples = data[name]["samples"]
        require(len(samples) == 69, f"{name}: incomplete input")
        for index, axis in enumerate(("east", "north"), start=1):
            actual = vectors["recorded" + name.capitalize(), axis]
            # BonnMotion also reports the initial position at initialization.
            expected = [(0, samples[0][index])] + [((s[0] + 50) / 1000, s[index]) for s in samples]
            require(all(abs(t - u) < 1e-12 and x == y for (t, x), (u, y) in zip(actual, expected, strict=True)),
                    f"{name}: recorded {axis} positions or timestamps differ")


def roadside(case, stamps):
    expected = {
        "Unwarned": "detect",
        "Direct": "detect send receive direct",
        "Onboard": "detect send receive can forward brake",
        "Delayed": "detect send receive can forward brake",
        "RadioLoss": "detect send",
        "Outage": "detect send receive can drop",
        "Narrow": "",
        "Disabled": "detect send receive",
    }[case].split()
    require(list(stamps) == expected, f"{case}: unexpected stages {stamps}")
    if expected:
        require(stamps["detect"] == 0.9 and stamps.get("send", 0.9) == 0.9, f"{case}: alarm time")
    if "receive" in stamps:
        rx = stamps["receive"]
        require(0 < rx - stamps["send"] < 0.001, f"{case}: radio delivery time")
        for stage in ("can", "direct"):
            if stage in stamps:
                require(stamps[stage] == rx, f"{case}: {stage} request time")
    if "drop" in stamps:
        require(stamps["can"] < stamps["drop"] < 0.95, "Drop outside outage")
    if "brake" in stamps:
        delay = 0.1 if case == "Delayed" else 0
        require(stamps["can"] + delay < stamps["forward"] < stamps["brake"] < 0.905 + delay,
                f"{case}: gateway or actuator timing")
    return 1.1 if case == "Delayed" else 1.0


def rider(case, vectors, stamps):
    period = {"D2D200": 200, "D2D500": 500}.get(case, 100)
    tx = vectors["connectedRider.vam", "reportSubmitted"]
    rx = vectors["car.vam", "reportReceived"]
    expected = [(ms / 1000, 35 if (ms - 250) % 2000 == 0 else 34) for ms in range(250, 7051, period)]
    require(tx == expected, f"{case}: VAM times or lengths")
    lost, stale = case == "D2DLoss", case == "D2DStale"
    require(len(rx) == (0 if lost else len(tx)), f"{case}: VAM deliveries")
    ages = vectors["car.vam", "reportAge"]
    reports = []
    for i, (t, size) in enumerate(tx):
        received = None if lost else rx[i][0]
        reports.append([t, received])
        if not lost:
            require(rx[i][1] == size and 0 < received - t < 0.001, f"{case}: VAM delivery {i}")
            require(ages[i][0] == received and abs(ages[i][1] - (received - t) - (0.3 if stale else 0)) < 1e-10,
                    f"{case}: report age {i}")
    require(len(ages) == len(rx) and vectors["car.vam", "objectId"] == [(t, 20) for t, _ in rx] and
            vectors["car.vam", "objectSpeed"] == [(t, 6.98) for t, _ in rx], f"{case}: decoded rider samples")
    require(vectors["car.risk", "staleReport"] == ([(t, 1) for t, _ in rx] if stale else []),
            f"{case}: freshness decisions")
    if case == "D2DBusy":
        starts = []
        for i in range(8):
            bursts = vectors[f"background[{i}].cam", "camTransmitted"]
            require(len(bursts) == 7, f"CAM burst {i}")
            starts.append(bursts[0][0])
        # These are PHY starts, so contending CAMs may wait for one another.
        require(0.9499 <= min(starts) < 0.95 < max(starts) < 0.953, "CAM burst timing")

    active = not (lost or stale or case == "RiderNarrow")
    expected_stages = {"Cooperative": ["detect", "send", "receive"], "Fallback": ["detect", "send"]}.get(case, [])
    require(list(stamps) == expected_stages + (["can", "forward", "brake"] if active else []),
            f"{case}: unexpected stages {stamps}")
    if expected_stages:
        require(stamps["detect"] == stamps["send"] == 0.9, f"{case}: roadside alarm")
    if case == "Cooperative":
        require(0.9 < stamps["receive"] < 0.901, "Cooperative: DENM arrival")
    # Focus the replay on the first scheduled report after the roadside
    # threshold, even if it is lost or rejected.
    index = next(i for i, (t, _) in enumerate(tx) if t >= 0.9)
    issued, received = reports[index]
    stamps["fix"] = issued
    if received is not None:
        stamps["vam"] = received
    require(vectors["car.risk", "crossingRisk"] == ([(received, 1)] if active else []), f"{case}: local decision")
    if active:
        car, through = (vectors["car.risk", name] for name in ("turningEta", "throughEta"))
        require(car[-1][0] == through[-1][0] == received and 0 < car[-1][1] <= 2 and
                0 < through[-1][1] <= 2 and 0.1 < abs(car[-1][1] - through[-1][1]) <= 0.5,
                f"{case}: arrival estimates")
        require(stamps["can"] == stamps.get("receive", received) and
                stamps["can"] < stamps["forward"] < stamps["brake"] < stamps["can"] + 0.005,
                f"{case}: first trigger and onboard sequence")
    return reports, 1.0 if case == "Cooperative" else round(issued + 0.1, 2)


def live(case, vectors):
    stamps = {}
    onboard = case not in ("Unwarned", "Direct", "Narrow")
    equipped = case in RIDER_CASES or case == "RiderNarrow"
    for stage, key in STAGES.items():
        if key[0].startswith("onboard.") and not onboard:
            continue
        if stage == "send" and equipped and case not in ("Cooperative", "Fallback"):
            require(key not in vectors, f"{case}: unexpected roadside source")
            continue
        events = vectors[key]
        if events:
            (time, value), = events
            require(value == (54 if stage in ("send", "receive") else 0 if stage == "direct" else 1),
                    f"{case}: unexpected {stage} value")
            stamps[stage] = time
    result = {}
    if equipped:
        result["reports"], slowdown = rider(case, vectors, stamps)
    else:
        slowdown = roadside(case, stamps)
    series = [vectors["detector", name] for name in MOTION]
    for name, points in zip(MOTION, series):
        require([t for t, _ in points] == [i / 20 for i in range(1, 142)] and
                all(math.isfinite(v) for _, v in points), f"{case}: missing or invalid {name} samples")
    motion = [[point[1] for point in frame] for frame in zip(*series)]
    for i, (distance, other, speed, through) in enumerate(motion):
        require(abs(through - 6.98) < 1e-8 and abs(other - (18.0549 - i * 0.05 * 6.98)) < 1e-6,
                f"{case}: through rider changed at step {i}")
        if "brake" not in stamps and "direct" not in stamps:
            require(abs(speed - 4.73) < 1e-8 and abs(distance - (13.3743 - i * 0.05 * 4.73)) < 1e-6,
                    f"{case}: uncommanded motion at step {i}")
    if "brake" in stamps or "direct" in stamps:
        first = next(i for i, row in enumerate(motion) if row[2] < 4.73 - 1e-8)
        require((first + 1) / 20 == slowdown, f"{case}: first speed decrease")
        stamps["slower"] = (first + 1) / 20
        # First sample where the rear of the rider is beyond the crossing point.
        clear = next(row for row in motion if row[1] < -1.95)
        margin = 6.74955 - 4.73 * (slowdown - 1)
        require(clear[2] == 0 and abs(clear[0] - margin) < 1e-6 and motion[-1][0] < 0,
                f"{case}: stopping distance or restart")
    print(f"{case}: {stamps}", flush=True)
    return dict(events=stamps, motion=motion, **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true", help="replace embedded data in doc/replay.html")
    args = parser.parse_args()
    data = json.loads((HERE / "event.json").read_text())
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        recorded(data, simulate(root / "Recorded", "Recorded"))
        runs = {case: live(case, simulate(root / case, case)) for case in CASES[1:]}
        live("Narrow", simulate(root / "Narrow", "Direct", "--*.detector.maxSeparation=0.1s"))
        live("Disabled", simulate(root / "Disabled", "Onboard",
                                  "--*.onboard.source.app[0].acceptCrossingRisk=false"))
        runs.update({case: live(case, simulate(root / case, case)) for case in RIDER_CASES})
        live("RiderNarrow", simulate(root / "RiderNarrow", "D2D", "--*.detector.maxSeparation=0.1s"))
    require(runs["Direct"]["motion"] == runs["Onboard"]["motion"], "Direct and onboard samples differ")
    require(runs["Cooperative"]["motion"] == runs["Onboard"]["motion"], "Cooperative and roadside samples differ")
    require(runs["Fallback"]["motion"] == runs["D2D"]["motion"], "Fallback and rider-only samples differ")
    require(runs["D2DBusy"]["events"]["vam"] > runs["D2D"]["events"]["vam"] and
            runs["D2DBusy"]["events"]["brake"] == runs["D2D"]["events"]["brake"], "Busy channel timing")
    if args.update:
        for run in runs.values():
            run["motion"] = [[round(value, 6) for value in frame] for frame in run["motion"]]
        data["runs"] = runs
        player = HERE / "doc/replay.html"
        start = '<script id="salzburg-data" type="application/json">'
        before, after = player.read_text().split(start)
        payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
        player.write_text(before + start + payload + "</script>" + after.split("</script>", 1)[1])


if __name__ == "__main__":
    main()
