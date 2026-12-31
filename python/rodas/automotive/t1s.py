# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exploratory 10BASE-T1S data-symbol waveforms on a lossless three-arm junction."""
import argparse
import csv
from dataclasses import dataclass
import math
from pathlib import Path

# IEEE 802.3cg task force draft D0.3, clause 147 data code groups.
# This experiment starts at data nibbles, without framing or idle symbols.
DATA_CODES = (30, 9, 20, 21, 10, 11, 14, 15, 18, 19, 22, 23, 26, 27, 28, 29)
BIT_NS = 80


def data_bits(payload):
    """Transmit the low nibble first and each five-bit symbol LSB first."""
    return tuple((DATA_CODES[nibble] >> bit) & 1
                 for byte in payload for nibble in (byte & 15, byte >> 4) for bit in range(5))


def encode(bits, step_ns):
    """Unit-amplitude differential Manchester drive sampled on a regular grid."""
    if not isinstance(step_ns, int) or step_ns <= 0 or 40 % step_ns:
        raise ValueError("Sample interval must divide the 40 ns half-bit")
    samples = []
    level = -1
    for bit in bits:
        if bit not in (0, 1):
            raise ValueError("Expected binary data")
        level = -level
        samples.extend([level] * (40 // step_ns))
        if bit:
            level = -level
        samples.extend([level] * (40 // step_ns))
    return samples


@dataclass(frozen=True)
class Segment:
    # Each delay is one way. The source and receiver are matched to the line.
    source_ns: int = 20
    receiver_ns: int = 40
    stub_ns: int = 10
    line_ohm: float = 100
    load_ohm: float = math.inf

    def propagate(self, drive, step_ns):
        """Return junction, far-end and stub-end differential voltage samples."""
        delays = (self.source_ns, self.receiver_ns, self.stub_ns)
        if not isinstance(step_ns, int) or step_ns <= 0 or any(
                not isinstance(d, int) or d <= 0 or d % step_ns for d in delays):
            raise ValueError("Delays must be positive multiples of the sample interval")
        if not math.isfinite(self.line_ohm) or self.line_ohm <= 0 or not self.load_ohm >= 0:
            raise ValueError("Invalid line or load impedance")
        source, receiver, stub = (d // step_ns for d in delays)
        reflection = (1 if math.isinf(self.load_ohm) else
                      (self.load_ohm - self.line_ohm) / (self.load_ohm + self.line_ohm))
        # Equal characteristic impedances give junction voltage 2/3 times
        # the sum of incoming waves. Only the stub sends a reflection back.
        size = len(drive) + source + max(receiver, stub)
        junction = [0.] * size
        outgoing = [0.] * size
        for i in range(size):
            direct = drive[i - source] if source <= i < source + len(drive) else 0
            echo = reflection * outgoing[i - 2*stub] if i >= 2*stub else 0
            junction[i] = 2 * (direct + echo) / 3
            outgoing[i] = junction[i] - echo
        far = [0.] * receiver + junction[:-receiver]
        tap = [0.] * stub + [(1 + reflection) * v for v in outgoing[:-stub]]
        return junction, far, tap


def recover(samples, step_ns, start_ns, count, threshold=0.1, *, phase_ns=0):
    """Sample relative to each half-bit centre. Positive phase means later."""
    if (not isinstance(step_ns, int) or step_ns <= 0 or 20 % step_ns or
            not isinstance(start_ns, int) or start_ns < 0 or start_ns % step_ns or
            not isinstance(phase_ns, int) or phase_ns % step_ns or not -20 < phase_ns < 20 or
            count < 0 or not math.isfinite(threshold) or threshold < 0):
        raise ValueError("Invalid receiver timing or threshold")
    if len(samples) * step_ns < start_ns + count * BIT_NS:
        raise ValueError("Truncated waveform")
    previous = None
    bits = []
    for i in range(count):
        a, b = (samples[(start_ns + i * BIT_NS + offset + phase_ns) // step_ns] for offset in (20, 60))
        if not all(math.isfinite(v) and abs(v) > threshold for v in (a, b)):
            raise ValueError(f"Indeterminate level at bit {i}")
        if previous is not None and (a > 0) == (previous > 0):
            raise ValueError(f"Missing clock transition at bit {i}")
        bits.append(int((a > 0) != (b > 0)))
        previous = b
    return tuple(bits)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("payload", help="hexadecimal data bytes")
    parser.add_argument("output", type=Path)
    parser.add_argument("--step-ns", type=int, default=2)
    parser.add_argument("--stub-ns", type=int, default=10)
    parser.add_argument("--load-ohm", type=float, default=math.inf)
    parser.add_argument("--phase-ns", type=int, default=0,
                        help="sample offset from each half-bit centre on the sample grid (-20 < offset < 20)")
    args = parser.parse_args()
    segment = Segment(stub_ns=args.stub_ns, load_ohm=args.load_ohm)
    bits = data_bits(bytes.fromhex(args.payload))
    drive = encode(bits, args.step_ns)
    junction, far, tap = segment.propagate(drive, args.step_ns)
    with args.output.open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["time_ns", "incident_V", "junction_V", "receiver_V", "stub_V"])
        for i, voltage in enumerate(junction):
            writer.writerow([i * args.step_ns, drive[i] if i < len(drive) else 0, voltage, far[i], tap[i]])
    received = recover(far, args.step_ns, segment.source_ns + segment.receiver_ns, len(bits), phase_ns=args.phase_ns)
    if received != bits:
        raise SystemExit("Recovered data differs from transmitted bits")
    print(f"Recovered {len(bits)} line bits with known sampling phase")


if __name__ == "__main__":
    main()
