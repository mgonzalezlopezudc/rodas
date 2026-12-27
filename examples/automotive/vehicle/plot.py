# SPDX-License-Identifier: LGPL-3.0-or-later
"""Plot per-command stage times for run 0 of each VehicleZones configuration."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
from omnetpp.scave import results


CASES = ("Awake", "Loaded", "Policed", "Sleeping", "SleepingLoaded", "SleepingPoliced", "Batched", "BadTag")
EVENTS = (("source.app[0]", "brakeCommandSerial"), ("generate.cpu", "ecuSent"),
          ("talker", "ingress"), ("talker.gateway", "batchSize"), ("listener.gateway", "canSubmitted"),
          ("verify.cpu", "ecuReleased"), ("sink", "authenticationResult"))
STAGES = ("Generate", "First CAN FD", "Batch wait", "Ethernet", "Second CAN FD", "Verify")
COLORS = ("#485471", "#6db1dd", "#d49732", "#3b67ab", "#168779", "#9d6387")


def measure(folder):
    files = []
    for case in CASES:
        path, = (folder / case).glob("*.vec")
        files.append(str(path))
    results.set_inputs(files)
    vectors = results.get_vectors(" OR ".join(f'name =~ "{event}:vector"' for _, event in EVENTS),
                                  include_runattrs=True, omit_empty_vectors=True)
    for case in CASES:
        times = []
        for module, event in EVENTS:
            selected = vectors[(vectors.configname == case) & (vectors.module == "VehicleZones." + module)
                               & (vectors.name == event + ":vector")]
            row, = selected.itertuples()
            time, = row.vectime
            times.append(time)
        yield np.diff(times) * 1000, int(row.vecvalue[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--output", type=Path, default=Path("vehicle.png"))
    args = parser.parse_args()
    fig, ax = plt.subplots(figsize=(10.6, 5.5))
    fig.subplots_adjust(left=.18, right=.985, bottom=.16, top=.79)
    fig.text(.028, .925, "Where the brake command spends its time", fontsize=17, weight="bold", color="#182c42")
    fig.text(.028, .86, "One snapshot per run   /   100 Mbit/s uplink   /   500 µs startup when asleep",
             fontsize=10, color="#485471")
    ax.axvline(2, color="#a13339", linewidth=1.5, linestyle="--", zorder=1)
    ax.text(2.04, -.65, "2 ms budget", color="#a13339", fontsize=9)
    for i, (times, result) in enumerate(measure(args.folder)):
        y = i + .4 * (i >= 3) + .4 * (i >= 6)
        start = 0
        for color, duration in zip(COLORS, times):
            ax.barh(y, duration, left=start, color=color, height=.6)
            start += duration
        label = f"{start:.3f}" + ("  rejected" if result else "")
        ax.text(start + .07, y, label, va="center", fontsize=9, color="#a13339" if result or start > 2 else "#182c42")
    ax.set_yticks([0, 1, 2, 3.4, 4.4, 5.4, 6.8, 7.8], CASES)
    ax.set(xlim=(0, 6.5), ylim=(8.4, -1), xlabel="Time from admission to authentication decision (ms)")
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6, labelcolor="#24344e")
    ax.grid(axis="x", color="#dde4ed", linewidth=.7)
    ax.set_axisbelow(True)
    fig.legend(handles=[Patch(color=c, label=s) for c, s in zip(COLORS, STAGES)],
               ncol=6, loc="lower center", frameon=False, handlelength=1, fontsize=9)
    fig.savefig(args.output, dpi=160)


if __name__ == "__main__":
    main()
