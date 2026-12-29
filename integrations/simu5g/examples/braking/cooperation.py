# SPDX-License-Identifier: LGPL-3.0-or-later
"""Record the two cooperation experiments and their matched controls."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from compare import HERE, ROOT, simulate

METRICS = ("reportSent", "reportQueued", "reportRelayed", "reportReceived", "reportDropped",
           "queueDropped", "risk", "speedCommand", "controlReleased", "servingCell", "queueWait")


def record(folder, case):
    crossing = case.startswith("MecPerception")
    sumo = HERE / "cooperation-crossing.sumocfg" if crossing else ROOT / "examples/automotive/connected/cars.sumocfg"
    data = simulate(case, 0, folder, ("-f", "cooperation.ini"), METRICS, sumo)
    relay = "mecHost.independentMecApp[0]"
    rear = "ue[1].app[0]"
    vehicles = ET.parse(folder / "positions.xml").findall("timestep/vehicle")
    row = dict(case=case, sent=sum(len(samples) for (_, name), samples in data.items() if name == "reportSent"),
               queued=len(data[relay, "reportQueued"]), forwarded=len(data[relay, "reportRelayed"]),
               dropped=len(data[relay, "queueDropped"]), rear_received=len(data[rear, "reportReceived"]),
               rear_commands=len(data[rear, "speedCommand"]), releases=len(data[rear, "controlReleased"]),
               collisions=len(ET.parse(folder / "collisions.xml").findall("collision")))
    for name in ("middle", "rear"):
        speeds = [float(v.get("speed")) for v in vehicles if v.get("id") == name]
        row[f"{name}_min_mps"] = min(speeds)
        row[f"{name}_last_mps"] = speeds[-1]
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    parent = ROOT / "out"
    parent.mkdir(exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="cooperation-", dir=parent))
    print(directory, flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        cases = [base + suffix for base in ("MecPlatoon", "MecPerception")
                 for suffix in ("", "NoReports", "Stale", "Overload")]
        rows = list(pool.map(lambda case: record(directory / case, case), cases))
    with (directory / "summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
