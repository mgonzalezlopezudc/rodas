# SPDX-License-Identifier: LGPL-3.0-or-later
"""Record the selection window across 10.24 seconds on an absolute slot grid."""
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "misc/cellular"))
from check_sidelink import run, select


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["mu", "priority", "time_s", "bitmap_pairs", "reported_pairs", "selected", "delivered_s"])
    for mu, priority in ((0, 1), (0, 8), (1, 1), (2, 1)):
        scale = 2 ** mu
        thresholds = [-80] * 64
        thresholds[16] = -90
        events = run("release", "Pc5Collision", [
            "--*.front.brake.brakeTime=10234ms", "--*.middle.brake.brakeTime=10134ms",
            '--*.pool.poolBitmap="11001"', f"--*.pool.numerology={mu}",
            f"--*.pool.competitorPriority={priority}", f"--*.pool.retainedPercent={20 + 15 * mu}",
            f"--*.pool.selectionEndSlots={12 * scale}", f"--*.pool.sensingProcessingSlots={2 if mu == 2 else 1}",
            '--*.pool.rsrpThresholds="' + " ".join(map(str, thresholds)) + '"',
        ], 10260)
        report, = select(events, "filter", tx="source")
        grid = [f"{s}:{c}" for s in range(10234 * scale + 2, 10246 * scale + 1)
                if "11001"[s % 5] == "1" for c in (0, 1)]
        selected = [e["physical"] + ":" + e["subchannel"] for e in select(events, "attempt", tx="source")]
        times = [str(e["time"]) for e in select(events, "delivered", tx="source", rx="destination")]
        writer.writerow([mu, priority, report["time"], " ".join(grid), " ".join(report["pairs"]),
                         " ".join(selected), " ".join(times)])


if __name__ == "__main__":
    main()
