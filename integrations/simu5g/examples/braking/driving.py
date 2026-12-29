# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the advanced driving cases and retain NR, MEC and SUMO measurements."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from compare import HERE, ROOT, simulate


CASES = ("DrivingPlatoon", "DrivingPredecessor", "DrivingPlatoonSilent", "DrivingDegraded",
         "DrivingFixed", "DrivingMigration", "DrivingCold", "DrivingSlow",
         "DrivingFusion", "DrivingFusionLocal", "DrivingFusionClear",
         "DrivingCrossing", "DrivingCrossingSilent", "DrivingMerge", "DrivingMergeSilent")
METRICS = ("reportSent", "occluded", "commandRejected", "controlMode", "controlReleased",
           "speedCommand", "serviceStarted", "migrationStarted", "restoredTracks", "serviceDrop",
           "processedSource", "observerCount", "fusedX", "reservation", "spacingError")


def record(directory, case, seed):
    folder = directory / f"{case}-{seed}"
    sumo = ROOT / "examples/automotive/connected/cars.sumocfg"
    for prefix, filename in (("DrivingFusion", "cooperation-crossing"),
                             ("DrivingCrossing", "driving-crossing"), ("DrivingMerge", "driving-merge")):
        if case.startswith(prefix):
            sumo = HERE / f"{filename}.sumocfg"
            break

    options = ["-f", "driving.ini"]
    options.extend(f"--**.{name}:vector*.vector-recording=true" for name in METRICS)
    options.append("--**.vector-recording=false")
    results = simulate(case, seed, folder, options, METRICS, sumo)

    return summarize(folder, case, seed, results)


def summarize(folder, case, seed, results):
    def series(module, name):
        return results[f"DrivingNetwork.{module}", name]

    def first(samples):
        return round(samples[0][0], 6) if samples else None

    west = "mecHost.independentMecApp[0]"
    east = "mecHostEast.independentMecApp[0]"
    rear = "ue[1].app[0]"
    middle = "ue[2].app[0]"
    moved = series(east, "serviceStarted")
    restored = series(east, "restoredTracks")
    leader = [(t, value) for t, value in series(rear, "controlMode") if value == 2]
    after_move = [(t, value) for t, value in leader if moved and t >= moved[0][0]]
    row = dict(case=case, seed=seed, migration_s=first(series(west, "migrationStarted")),
               restart_s=first(moved), restored_tracks=int(restored[0][1]) if restored else None,
               west_reports=len(series(west, "processedSource")), east_reports=len(series(east, "processedSource")),
               service_drops=sum(len(series(host, "serviceDrop")) for host in (west, east)),
               rear_blocked=len(series(rear, "occluded")),
               two_observers=sum(value == 2 for _, value in series(west, "observerCount")),
               reserved_s=first(series(west, "reservation")),
               rear_leader=len(leader), first_leader_after_move_s=first(after_move),
               rear_predecessor=sum(value == 1 for _, value in series(rear, "controlMode")),
               first_rear_limit_s=first(series(rear, "speedCommand")),
               first_rear_release_s=first(series(rear, "controlReleased")),
               rear_limits=len(series(rear, "speedCommand")), middle_limits=len(series(middle, "speedCommand")),
               collisions=len(ET.parse(folder / "collisions.xml").findall("collision")))
    steps = ET.parse(folder / "positions.xml").findall("timestep")
    for name in ("middle", "rear"):
        cars = [(float(step.get("time")), car) for step in steps
                if (car := step.find(f"vehicle[@id='{name}']")) is not None]
        speeds = [float(car.get("speed")) for _, car in cars]
        row[f"{name}_min_mps"] = min(speeds)
        row[f"{name}_last_mps"] = speeds[-1]
        row[f"{name}_first_slow_s"] = next((cars[i][0] for i in range(1, len(cars))
                                            if speeds[i] < speeds[i - 1]), None)
        # FCD timestamps refer to SUMO steps. Record front-bumper passage
        # at the nominal conflict point along each approach.
        if case.startswith(("DrivingCrossing", "DrivingMerge")):
            southbound = case.startswith("DrivingCrossing") and name == "middle"
            row[f"{name}_pass_s"] = next((t for t, car in cars if
                                          (float(car.get("y")) <= 100 if southbound
                                           else float(car.get("x")) >= 100)), None)
        else:
            row[f"{name}_pass_s"] = None
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", choices=CASES, nargs="+", default=CASES)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0])
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1 or len(set(args.cases)) != len(args.cases) or len(set(args.seeds)) != len(args.seeds):
        parser.error("Choose a positive job count and unique cases and seeds")
    parent = ROOT / "out"
    parent.mkdir(exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="driving-", dir=parent))
    print(directory, flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(record, directory, case, seed) for case in args.cases for seed in args.seeds]
        rows = [future.result() for future in futures]
    with (directory / "summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
