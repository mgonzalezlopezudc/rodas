# SPDX-License-Identifier: LGPL-3.0-or-later
"""Collect Mode 2 selector and feedback timing observations in two simulators."""

import argparse
import csv
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from replay import collect


def simulate(folder, name, config, settings):
    run = folder / name
    run.mkdir(parents=True, exist_ok=True)
    command = [
        "rodas", "--release", "--simu5g", "-u", "Cmdenv", "-c", config, "-r", "0",
        f"--result-dir={run}", "--cmdenv-express-mode=false", "--*.numUe=0",
        "--sim-time-limit=850ms", "--*.middle.brake.brakeTime=710ms",
        *(f"--*.pool.{key}={value}" for key, value in settings.items()),
    ]
    log = run / "run.log"
    with log.open("w") as stream:
        subprocess.run(command, cwd=Path(__file__).resolve().parents[2] / "examples/braking",
                       stdout=stream, stderr=subprocess.STDOUT, check=True)
    return collect(log)


def reference(binary, records):
    result = subprocess.run([binary], input="\n".join(records), text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return [line.split() for line in result.stdout.splitlines()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    folder = args.folder.resolve()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["case", "mu", "bitmap", "rx_priority", "retained_percent", "selector",
                     "initial", "increase_db", "retained_pairs", "data_slot", "feedback_slot"])
    table = [-80] * 64
    table[16] = -90  # Received priority 1, transmitted priority 3.
    thresholds = " ".join(map(str, table))
    for mu, priority, percent in [(0, 1, 20), (0, 2, 20), (1, 1, 35), (2, 1, 50)]:
        scale = 2 ** mu
        name = f"mu{mu}-rx{priority}"
        bitmap = "11001"
        events = simulate(folder, name, "Pc5Collision", {
            "poolBitmap": f'"{bitmap}"', "numerology": mu, "selectionEndSlots": 12 * scale,
            "sensingProcessingSlots": 2 if mu == 2 else 1, "retainedPercent": percent,
            "competitorPriority": priority, "rsrpThresholds": f'"{thresholds}"',
        })
        now = 810 * scale
        fields, pairs = [(f, p) for f, p in events["filter"] if f["tx"] == "source" and int(f["now"]) == now][-1]
        records = [f'{bitmap} {now} 2 {12 * scale} 50 {fields["repetitions"]} -80 3',
                   f"profile {mu} {percent} 0 2 {thresholds}"]
        for rx, _ in events["receive"]:
            if rx["rx"] == "source" and rx["control"] == "1" and int(rx["physical"]) < now:
                records.append(f'sci {rx["physical"]} {rx["subchannel"]} {priority} {rx["rsrpDbm"]}')
        rows = reference(args.binary, records)
        summary, = [r for r in rows if r[0] == "report"]
        prefix = [name, mu, bitmap, priority, percent]
        writer.writerow(prefix + ["RODAS", fields["total"], fields["thresholdIncreaseDb"],
                                  " ".join(f"{t}:{c}" for t, c in pairs), "", ""])
        writer.writerow(prefix + ["5G-LENA", summary[6], summary[8],
                                  " ".join(f"{r[1]}:{r[2]}" for r in rows if r[0] == "candidate"), "", ""])
    for bitmap, period in [("1", 1), ("1", 2), ("1000", 1), ("11101", 4)]:
        name = f"feedback-{bitmap}-{period}"
        events = simulate(folder, name, "Pc5Harq", {
            "poolBitmap": f'"{bitmap}"', "sourcePreference": 0, "feedbackPeriodSlots": period,
        })
        attempts = {(a["tree"], a["attempt"]): a["physical"] for a, _ in events["attempt"]}
        for feedback, _ in events["feedback"]:
            slot = attempts[feedback["tree"], feedback["attempt"]]
            rows = reference(args.binary, [f"{bitmap} {slot} 2 12 50 1 -80 3",
                                           f"profile 0 20 {period} 2 {thresholds}"])
            prefix = [name, 0, bitmap, "", ""]
            writer.writerow(prefix + ["RODAS", "", "", "", slot, feedback["physical"]])
            writer.writerow(prefix + ["5G-LENA", "", "", "", slot, rows[0][1]])


if __name__ == "__main__":
    main()
