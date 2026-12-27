#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise the Salzburg CPM controls and the private roadwork experiment."""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

if not __debug__:
    raise SystemExit("Run without Python optimization")

ROOT = Path(__file__).resolve().parents[3]
SALZBURG = ROOT / "showcases/wireless/itsg5/salzburg"
ROADWORK = ROOT / "examples/automotive/ivim"
PEDESTRIAN = ROOT / "examples/automotive/perception"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(folder, case, cwd, *overrides):
    folder.mkdir()
    log = folder / "run.log"
    with log.open("w") as stream:
        subprocess.run(["rodas", "--release", "-u", "Cmdenv", "-c", case, "-r", "0",
                        "--result-dir=" + str(folder), *overrides], cwd=cwd,
                       stdout=stream, stderr=subprocess.STDOUT, check=True)
    text = log.read_text()
    limit = "7.051s" if cwd == SALZBURG else "12s" if cwd == PEDESTRIAN else "6s"
    require("Simulation time limit reached -- at t=" + limit in text, f"{case}: incomplete run")
    vec = folder / f"{case}-#0.vec"
    sca = vec.with_suffix(".sca").read_text().splitlines()
    run_id, = [line[4:] for line in sca if line.startswith("run ")]
    require(run_id.startswith(case + "-0-") and "Assigned runID=" + run_id in text, f"{case}: run identity")
    output = folder / "vectors.csv"
    subprocess.run(["opp_scavetool", "export", "-F", "CSV-R", "-o", output, vec], check=True,
                   stdout=subprocess.DEVNULL)
    vectors = {}
    with output.open() as stream:
        for row in csv.DictReader(stream):
            if row["type"] != "vector":
                continue
            require(row["run"] == run_id, f"{case}: mixed run")
            key = row["module"], row["name"].split(":")[0]
            require(key not in vectors, f"{case}: duplicate vector {key}")
            times = map(float, row["vectime"].split())
            values = map(float, row["vecvalue"].split())
            vectors[key] = list(zip(times, values, strict=True))
    return vectors


def roadwork(vectors, case):
    sign = vectors["Roadwork.sign.advice", "submitted"]
    expected = [(0.5, 0), (1.5, 0)] + ([(3, 1)] if case != "LostCancellation" else []) + [(4.5 if case == "ShortCancellation" else 3.5, 0)]
    require(sign == expected, f"{case}: transmitted advice and replay")
    for vehicle in ("east", "west"):
        name = f"Roadwork.{vehicle}.advice"
        accepted = vectors[name, "accepted"]
        expected_status = [0, 0] if case == "LostCancellation" else [0, 0, 1]
        require([value for _, value in accepted] == expected_status, f"{case}: accepted updates {vehicle}")
        for (t, _), origin in zip(accepted, (0.5, 1.5, 3), strict=False):
            require(origin < t < origin + 0.001, f"{case}: reception time {vehicle}")
        speeds = vectors[name, "vehicleSpeed"]
        require(len(speeds) == 60 and all(abs(t - (i + 1) / 10) < 1e-9
                    for i, (t, _) in enumerate(speeds)), f"{case}: incomplete SUMO samples {vehicle}")
        if vehicle == "west":
            require(vectors[name, "activeLimit"] == [] and all(abs(v - 10) < 1e-9 for _, v in speeds),
                    f"{case}: opposite direction applied the restriction")
        else:
            limits = vectors[name, "activeLimit"]
            require([v for _, v in limits] == [6, 4, -1], f"{case}: requested limits")
            require(limits[0][0] == accepted[0][0] and limits[1][0] == accepted[1][0], f"{case}: request timing")
            require(limits[2][0] == (5 if case == "LostCancellation" else accepted[2][0]), f"{case}: withdrawal time")
            require(min(v for _, v in speeds) <= 4.01, f"{case}: SUMO did not respond")
            if case == "ConcurrentBrake":
                require(vectors["Roadwork.east.brake", "brakeEngaged"] == [(2, 1), (4, 0)], "Brake timeline")
                require(all(v == 0 for t, v in speeds if 3.1 <= t <= 4) and
                        any(v > 0 for t, v in speeds if t > 4), "Brake request was not preserved")
    print(f"{case}: update, replay, withdrawal and opposing direction verified")


def pedestrian(vectors, case):
    module = "PedestrianCrossing.car.perception"
    observed = vectors[module, "observed"]
    received = vectors[module, "received"]
    risk = vectors[module, "risk"]
    brake = vectors[module, "brake"]
    if case == "Hidden":
        require(not observed and not received and not risk and not brake, "Hidden: observation leaked")
        for source in ("roadside", "observer"):
            require(not vectors[f"PedestrianCrossing.{source}.perception", "observed"],
                    f"Hidden: {source} observed")
    elif case in ("Local", "LateWalker", "MidBlock"):
        require(not risk and not brake, f"{case}: unexpected warning")
        if case == "Local":
            require(not received and observed and observed[0][0] > 4, "Local: radio used or early observation")
        elif case == "LateWalker":
            require(received and received[0][0] > 8, "LateWalker: expected later observations")
        else:
            samples = dict(vectors[module, "usableSources"])
            require(samples[0.9] == 2 and samples[1.0] == 0 and
                    all(value == 0 for time, value in samples.items() if time >= 1),
                    "MidBlock: source expiry")
    else:
        sources = {int(v) for _, v in received}
        expected = {100} if case == "Roadside" else {101} if case == "Observer" else {100, 101}
        require(sources == expected and received[0][0] < 0.2, f"{case}: external observations")
        require(len(risk) == 1 and 3 < risk[0][0] < 5 and risk[0][1] == 1, f"{case}: risk")
        require(len(brake) == 2 and brake[0] == risk[0] and brake[1][1] == 0 and
                abs(brake[1][0] - risk[0][0] - 2) < 1e-12,
                f"{case}: brake hold")
        if case in ("Both", "Fine"):
            require(any(v >= 2 for _, v in vectors[module, "used"]), f"{case}: fusion not exercised")
    print(f"{case}: {len(received)} received, {len(risk)} warnings")


def main():
    with tempfile.TemporaryDirectory(prefix="rodas-extension-") as temporary:
        root = Path(temporary)
        for case in ("Cancellation", "LostCancellation", "ConcurrentBrake", "ShortCancellation"):
            roadwork(run(root / case, case, ROADWORK), case)
        for case in ("Local", "Roadside", "Observer", "Both", "Hidden", "LateWalker", "Fine", "MidBlock"):
            pedestrian(run(root / case, case, PEDESTRIAN), case)
        for case in ("Cpm", "CpmBlocked", "CpmAtLimit", "CpmOverLimit"):
            vectors = run(root / case, case, SALZBURG)
            risk = vectors["Salzburg.car.risk", "crossingRisk"]
            expect = case in ("Cpm", "CpmAtLimit")
            require(len(risk) == int(expect) and all(v == 1 for _, v in risk), f"{case}: risk decision")
            if case in ("CpmAtLimit", "CpmOverLimit"):
                age = vectors["Salzburg.car.risk", "decisionAge"]
                require(len(age) == 1 and abs(age[0][1] - (0.250 if expect else 0.251)) < 1e-9,
                        f"{case}: decision age")
            print(f"{case}: risk count {len(risk)}")
        vectors = run(root / "Offset", "Cpm", SALZBURG, "--*.car.risk.conflictX=100m")
        require(vectors["Salzburg.car.risk", "crossingRisk"] == [], "Offset: unexpected risk")
        print("Offset: distant conflict point produces no risk")


if __name__ == "__main__":
    main()
