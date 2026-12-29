# SPDX-License-Identifier: LGPL-3.0-or-later
"""Package one seed of the 15 driving experiments for offline replay."""

import argparse
import csv
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "integrations/simu5g/examples/braking"))
from driving import CASES, summarize

MODULES = {f"DrivingNetwork.ue[{i}].app[0]": name
           for i, name in enumerate(("front", "rear", "middle"))}
MODULES.update({"DrivingNetwork.mecHost.independentMecApp[0]": "west",
                "DrivingNetwork.mecHostEast.independentMecApp[0]": "east"})


def export_case(folder, case, seed):
    trace = (folder / "run.log").read_text()
    if "Simulation time limit reached" not in trace:
        raise ValueError(f"Incomplete run in {folder}")
    vectors = {}
    events = {}
    run_ids = set()
    with (folder / "events.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["type"] != "vector" or row["module"] not in MODULES:
                continue
            run_ids.add(row["run"])
            module, name = row["module"], row["name"].split(":")[0]
            series = list(zip(map(float, row["vectime"].split()),
                              map(float, row["vecvalue"].split()), strict=True))
            if (module, name) in vectors or any(a[0] > b[0] for a, b in zip(series, series[1:])):
                raise ValueError(f"Ambiguous or unordered {module}.{name}")
            vectors[module, name] = series
            if series:
                events[f"{MODULES[module]}.{name}"] = series
    if len(run_ids) != 1:
        raise ValueError(f"Mixed or missing run IDs in {folder}")
    run_id = run_ids.pop()
    if not run_id.startswith(f"{case}-") or f"Assigned runID={run_id}\n" not in trace:
        raise ValueError(f"Unexpected run ID in {folder}")
    # SUMO FCD labels a step by its start. The resulting sample is available
    # to the OMNeT++ manager at its end. These inputs all use 100 ms steps.
    interval = float(ET.parse(folder / "cars.sumocfg").find("time/step-length").get("value"))
    frames = []
    for step in ET.parse(folder / "positions.xml").findall("timestep"):
        time = float(step.get("time"))
        if interval != 0.1 or abs(time - len(frames) * interval) > 1e-8:
            raise ValueError(f"Unexpected sample interval in {folder}")
        frame = {"t": round(time + interval, 3)}
        for vehicle in step.findall("vehicle"):
            frame[vehicle.get("id")] = [float(vehicle.get(field)) for field in ("x", "y", "angle", "speed")]
        if not {"front", "rear", "middle"} <= frame.keys():
            raise ValueError(f"Incomplete vehicle sample in {folder}")
        frames.append(frame)
    return dict(id=run_id, frames=frames, events=events, stats=summarize(folder, case, seed, vectors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="directory printed by driving.py")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    runs = {case: export_case(args.input / f"{case}-{args.seed}", case, args.seed) for case in CASES}
    with (args.input / "summary.csv").open(newline="") as stream:
        summary = {row["case"]: row for row in csv.DictReader(stream) if int(row["seed"]) == args.seed}
    for case, run in runs.items():
        stats = {key: "" if value is None else str(value) for key, value in run["stats"].items()}
        if stats != summary[case]:
            raise ValueError(f"Summary and recording differ for {case}")
    args.output.mkdir(parents=True, exist_ok=True)
    data = json.dumps(runs, separators=(",", ":"), allow_nan=False)
    (args.output / "recordings.js").write_text(f"window.drivingRuns = {data};\n")
    with (args.output / "summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=summary[CASES[0]], lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary[case] for case in CASES)


if __name__ == "__main__":
    main()
