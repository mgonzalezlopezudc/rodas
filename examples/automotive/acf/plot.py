# SPDX-License-Identifier: LGPL-3.0-or-later
"""Plot the five direct-link timer budgets from a check.py result directory."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from omnetpp.scave import results

from check import capture

SWEEP = {"Immediate": 0, "Deadline": 250, "HalfMillisecond": 500, "Timer": 1000, "FullBatch": 4000}


def measure(root):
    inputs = []
    for name in SWEEP:
        path, = (root / name).glob("*.vec")
        inputs.append(str(path))
    results.set_inputs(inputs)
    vectors = results.get_vectors(
        'name =~ "ingress:vector" OR name =~ "canArbitrationWon:vector" OR '
        'name =~ "canSubmitted:vector" OR name =~ "batchSize:vector"',
        include_runattrs=True, omit_empty_vectors=True)

    def series(module, name):
        selected = vectors[(vectors.configname == config) & (vectors.module == "AcfNetwork." + module)
                           & (vectors.name == name + ":vector")]
        row, = selected.itertuples()
        return row

    rows = []
    for config in SWEEP:
        ingress = series("talker", "ingress").vectime
        batches = series("talker.gateway", "batchSize")
        closed = np.repeat(batches.vectime, batches.vecvalue.astype(int))
        submitted = series("listener.gateway", "canSubmitted").vectime
        won = series("listener.can.mac", "canArbitrationWon").vectime
        frames = capture(root / config / "sent.pcap", 1)
        if any(len(v) != 10 for v in (ingress, closed, submitted, won)) or len(frames) != len(batches.vectime):
            raise ValueError(f"{config} requires ten successful updates and one transmission per batch")
        occupancy = sum(len(frame) + 20 for frame in frames) * 8 / 100
        rows.append((np.mean(closed - ingress) * 1e6, occupancy, np.max(won - submitted) * 1e6))
    return np.array(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = measure(args.results)
    print("Budget, mean wait, total link time, max CAN access (all in us)")
    for budget, row in zip(SWEEP.values(), data):
        print(budget, *(f"{value:.2f}" for value in row))
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.35), sharey=True)
    titles = ["Mean gateway wait", "Total Ethernet time", "Longest CAN access delay"]
    for axis, title, values, color in zip(axes, titles, data.T, ["#205f88", "#00816e", "#b94f2f"]):
        bars = axis.barh(range(len(values)), values, height=0.56, color=color)
        axis.bar_label(bars, labels=[f"{v:,.2f}" for v in values], padding=4, fontsize=9)
        axis.set_xlim(0, max(values) * 1.48)
        axis.set_title(title, loc="left", fontsize=11, weight="bold", pad=10)
        axis.xaxis.set_visible(False)
        axis.spines[:].set_visible(False)
        axis.tick_params(length=0, pad=10)
    axes[0].invert_yaxis()
    axes[0].set_yticks(range(len(SWEEP)), [f"{v:,} µs" for v in SWEEP.values()])
    axes[0].set_ylabel("Maximum batch age", labelpad=10)
    fig.text(0.10, 0.04, "Times in µs   /   Ten updates per run   /   Direct 100 Mbit/s link   /   Seed 0", color="#455968")
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(args.output, dpi=175)


if __name__ == "__main__":
    main()
