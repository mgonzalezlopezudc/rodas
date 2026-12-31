# SPDX-License-Identifier: LGPL-3.0-or-later
"""Record the effect of receiver phase for a lossless line with an open stub."""
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "python"))
from rodas.automotive.t1s import Segment, data_bits, encode, recover


def observe(samples, step, phase, bits):
    try:
        actual = recover(samples, step, 60, len(bits), phase_ns=phase)
    except ValueError as exc:
        return str(exc)
    return f"{sum(x != y for x, y in zip(actual, bits, strict=True))} differing bits"


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["stub_ns", "phase_ns", "grid_2ns", "grid_1ns"])
    bits = data_bits(bytes(range(64)))
    for delay in (10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 40):
        segment = Segment(stub_ns=delay)
        waves = {step: segment.propagate(encode(bits, step), step)[1] for step in (2, 1)}
        for phase in range(-18, 20, 2):
            writer.writerow([delay, phase, *(observe(signal, step, phase, bits) for step, signal in waves.items())])
