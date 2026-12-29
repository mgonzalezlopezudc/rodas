# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare Mode 2 filter output and deadline decisions at the sixth source request."""

import argparse
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def observe(mode, folder, bitmap, budget, minimum):
    options = [
        "--cmdenv-express-mode=false", "--sim-time-limit=830ms", "--*.numUe=0",
        "--*.front.brake.brakeTime=310ms", "--*.front.brake.repetitionInterval=100ms",
        "--*.front.brake.repetitionDuration=600ms", f'--*.pool.poolBitmap="{bitmap}"',
        "--*.pool.sourcePreference=0", "--*.pool.reselectionCounter=5",
        "--*.pool.selectionEndSlots=2", f"--*.pool.packetDelayBudget={budget}ms",
    ]
    if minimum is not None:
        options.append(f"--*.pool.selectionWindowMinSlots={minimum}")
    result = subprocess.run(
        [ROOT / "bin/rodas", f"--{mode}", "--simu5g", "-u", "Cmdenv", "-c", "Pc5", "-r", "0",
         f"--result-dir={folder}", *options],
        cwd=ROOT / "integrations/simu5g/examples/braking", stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True,
    )
    require(result.returncode == 0 and "Simulation time limit reached" in result.stdout, result.stdout[-2000:])
    events = []
    for line in result.stdout.splitlines():
        if "|CellularBraking.pool|mode2 " in line:
            time, _, record = line.split("|", 2)
            _, kind, *items = record.split()
            fields = dict(item.split("=", 1) for item in items if "=" in item)
            pairs = [item for item in items if ":" in item]
            events.append((float(time), kind, fields, pairs))
    return events


def check(mode, bitmap, budget, minimum, end, total, reset, slots, selected):
    with tempfile.TemporaryDirectory() as folder:
        events = observe(mode, folder, bitmap, budget, minimum)
    missed = [int(f["physical"]) for t, kind, f, _ in events
              if kind == "unmonitored" and f["station"] == "source" and 710 <= int(f["physical"]) < 809]
    require(missed == [712], missed)
    source = [(t, kind, f, pairs) for t, kind, f, pairs in events if t >= 0.810 and f.get("tx") == "source"]
    (time, report, candidates), = [(t, f, pairs) for t, kind, f, pairs in source if kind == "filter"]
    expected = dict(now=810, reevaluation=0, windowStart=812, windowEnd=end, senseStart=710,
                    senseEnd=809, total=total, resetMissed=reset, thresholdIncreaseDb=0, remaining=2*len(slots))
    require(time == 0.810 and all(int(report[k]) == v for k, v in expected.items()), report)
    require(candidates == [f"{slot}:{channel}" for slot in slots for channel in (0, 1)], candidates)
    (time, kind, decision), = [(t, kind, f) for t, kind, f, _ in source if kind in ("selected", "drop")]
    require(time == 0.810, decision)
    if selected is None:
        require(kind == "drop" and decision["reason"] == "noCandidate", decision)
    else:
        require(kind == "selected" and int(decision["physical"]) == selected and decision["subchannel"] == "0", decision)
    print(f"PASS bitmap={bitmap} budget={budget}ms minimum={minimum} candidates={candidates} decision={kind}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("debug", "release"), default="release")
    mode = parser.parse_args().mode
    # At slot 810 the previous transmission projects onto both pairs in slot 812.
    check(mode, "1", 3, None, 812, 2, 1, [812], 812)
    check(mode, "1", 3, 5, 813, 4, 0, [813], None)
    check(mode, "1", 6, 5, 815, 8, 0, [813, 814, 815], 813)
    check(mode, "1000", 6, 5, 815, 2, 1, [812], 812)
