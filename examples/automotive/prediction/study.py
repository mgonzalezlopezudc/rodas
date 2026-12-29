# SPDX-License-Identifier: LGPL-3.0-or-later
"""Launch the crossing, scheduling, urban and gateway comparisons."""
import argparse
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "resilience"))
import campaign

SCHEDULERS = ("Refresh", "Motion", "TrafficAware", "Risk", "Deadline")
URBAN = ("UrbanQuiet", "UrbanBusy")
FAULTS = ("BrakeFaultBaseline", "BrakeCanContention", "BrakeEthernetOverload", "BrakeBatching",
          "BrakeClockAhead", "BrakeClockBehind", "BrakeCounterRepeat", "BrakeGatewayRestart",
          "BrakeRedundant", "BrakeRedundantFailure", "BrakeSingleFailure")


def matrix(full):
    for policy in (*campaign.POLICIES, "swept"):
        yield "Repeat", policy, 0
    for case in ("NoisyGap", "NearMiss"):
        for seed in range(12, 18 if full else 13):
            for policy in ("kalman", "swept"):
                yield case, policy, seed
    for case in ("Oblique", "Diverging", "ClearAngle"):
        for policy in ("kalman", "swept"):
            yield case, policy, 0
    for case in ("Slick", "DelayedRamp", *SCHEDULERS):
        yield case, "swept", 0
    for case in (*URBAN, *FAULTS):
        yield case, "kalman", 0
    if full:
        for seed in range(12, 18):
            yield "Buffered", "swept", seed
        yield "Complex", "swept", 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["release", "debug"], default="release")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--resume", type=Path)
    args = parser.parse_args()
    runs = list(matrix(args.full))
    root = args.resume or Path(tempfile.mkdtemp(prefix="prediction-", dir=campaign.ROOT / "out"))
    root = root.resolve()
    print(root, flush=True)
    folders = {case: HERE.parent / "urban" if case in URBAN else
               HERE.parent / "brakefaults" if case in FAULTS else HERE for case, _, _ in runs}
    campaign.launch(root, args.mode, runs, args.jobs, folders)


if __name__ == "__main__":
    main()
