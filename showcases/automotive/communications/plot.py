# SPDX-License-Identifier: LGPL-3.0-or-later
"""Plot the phase 4 comparison from the result directory printed by the runner."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from omnetpp.scave import results


CONFIGS = ["Zonal", "Scheduled", "LateWindow"]
INK = "#14334b"
GREEN = "#00766d"
RUST = "#b73e1a"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    files = [args.directory / f"{name}-0" / f"{name}-#0.vec" for name in CONFIGS]
    results.set_inputs([str(path.resolve()) for path in files])
    frame = results.get_vectors(
        'module =~ "**.actuator.**" AND name =~ "delay:vector"',
        include_attrs=True, include_runattrs=True,
    )
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "rodas", "font.size": 12,
                         "text.color": INK, "xtick.color": INK, "ytick.color": INK})
    fig, axis = plt.subplots(figsize=(9, 3.3), layout="constrained")
    for row, name in enumerate(CONFIGS):
        vector, = frame[frame.configname == name].itertuples()
        if vector.unit != "s" or len(vector.vecvalue) != 13 or str(vector.runnumber) != "0":
            raise ValueError(f"{name} requires run 0 and 13 delays in seconds")
        ms = vector.vecvalue * 1000
        # The maximum describes this one release schedule, not a latency bound.
        high = max(ms)
        axis.barh(row, high, height=0.46, color=RUST if high > 2 else GREEN)
        axis.text(high + 0.045, row, f"{high:.3f}", va="center", weight="bold")
    axis.axvline(2, color=INK, ls="--", lw=1.5)
    axis.text(2.045, -0.5, "2 ms deadline", va="center")
    axis.set_yticks(range(len(CONFIGS)), CONFIGS)
    axis.set_xlim(0, 3.2)
    axis.set_ylim(2.55, -0.88)
    axis.set_axisbelow(True)
    axis.grid(axis="x", color="#dce6ed")
    axis.spines[:].set_visible(False)
    axis.tick_params(length=0, pad=8)
    axis.set_xlabel("Maximum time from sampling to actuation (ms)", labelpad=10)
    fig.savefig(args.output, metadata={"Date": None})
    plt.close(fig)
    if args.output.suffix == ".svg":
        # Matplotlib leaves spaces at line endings inside SVG paths.
        lines = args.output.read_text().splitlines()
        args.output.write_text("\n".join(line.rstrip() for line in lines) + "\n")


if __name__ == "__main__":
    main()
