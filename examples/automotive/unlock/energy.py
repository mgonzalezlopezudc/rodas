# SPDX-License-Identifier: LGPL-3.0-or-later
"""Integrate illustrative controller power over the unlock experiment."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
import sys


def residence(path, node, end):
    signals = {"canControllerSleeping:vector": "sleep", "canControllerReady:vector": "ready"}
    ids, events = {}, {}
    for line in path.read_text().splitlines():
        if line.startswith("vector "):
            _, index, module, signal, _ = line.split()
            if module == f"UnlockNetwork.{node}.can[0].mac" and signal in signals:
                ids[index] = signals[signal]
        elif line and line[0].isdigit():
            index, _, time, value = line.split()
            if index in ids:
                events.setdefault(Decimal(time), {})[ids[index]] = int(value)
    # Merge simultaneous sleep and readiness transitions before timing the next state.
    elapsed = dict.fromkeys(("sleep", "startup", "ready"), Decimal(0))
    times = sorted(events)
    if not times or times[0] != 0 or len(events[0]) != 2 or times[-1] > end:
        raise ValueError(f"{path}: incomplete or out-of-range {node} trace")
    current = {}
    for start, stop in zip(times, times[1:] + [end]):
        current.update(events[start])
        state = {(1, 0): "sleep", (0, 0): "startup", (0, 1): "ready"}[current["sleep"], current["ready"]]
        elapsed[state] += stop - start
    return elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="result folder printed by unlock/check.py")
    parser.add_argument("--watts", nargs=3, metavar=("SLEEP", "STARTUP", "READY"), type=Decimal,
                        default=[Decimal("0.01"), Decimal("1.5"), Decimal("1")],
                        help="assumed W per controller, default 0.01 1.5 1")
    args = parser.parse_args()
    if any(not w.is_finite() or w < 0 for w in args.watts):
        parser.error("powers must be nonnegative and finite")
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(("case", "controller", "sleep_ms", "startup_ms", "ready_ms", "illustrative_mJ"))
    for name in ("Always", "Full", "Selective", "Reject", "NoDoor"):
        folder = args.folder / (name + "-0")
        if "Simulation time limit reached -- at t=0.1s" not in (folder / "run.log").read_text():
            raise ValueError(f"{name} requires the complete 100 ms run")
        path, = folder.glob("*.vec")
        for node in ("body", "lock", "unrelated"):
            times = residence(path, node, Decimal("0.1"))
            milliseconds = [duration * 1000 for duration in times.values()]
            energy = sum(ms * power for ms, power in zip(milliseconds, args.watts))
            output.writerow((name, node, *(f"{value:.6f}" for value in [*milliseconds, energy])))


if __name__ == "__main__":
    main()
