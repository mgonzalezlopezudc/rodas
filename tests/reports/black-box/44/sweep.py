# SPDX-License-Identifier: LGPL-3.0-or-later
"""Tabulate receiver observations on an ideal stub with a known arrival time."""

import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "python"))
from rodas.automotive.t1s import Segment, data_bits, encode, recover


def observe(segment, bits, step):
    drive = encode(bits, step)
    _, far, _ = segment.propagate(drive, step)
    arrival = segment.source_ns + segment.receiver_ns
    samples = far[(arrival + 20) // step:(arrival + len(drive) * step) // step:40 // step]
    try:
        decoded = recover(far, step, arrival, len(bits))
        observation = f"{sum(x != y for x, y in zip(decoded, bits, strict=True))} differing bits"
    except ValueError as exc:
        observation = str(exc)
    return samples, observation


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["stub_ns", "load_ohm", "min_abs_V", "max_grid_delta_V", "outcome_2ns", "outcome_1ns"])
    bits = data_bits(bytes(range(64)))
    for delay in (10, 20, 30, 40):
        for load in (0, 25, 50, 100, 200, 400, float("inf")):
            segment = Segment(stub_ns=delay, load_ohm=load)
            coarse, first = observe(segment, bits, 2)
            fine, second = observe(segment, bits, 1)
            delta = max(abs(x - y) for x, y in zip(coarse, fine, strict=True))
            writer.writerow([delay, load, f"{min(map(abs, fine)):.8g}", f"{delta:.8g}", first, second])


if __name__ == "__main__":
    main()
