# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check receipt expiry and ingress gate edges in two automotive TSN examples."""
import argparse
from decimal import Decimal
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "examples/automotive"
MS = 10**9  # picoseconds
CLOCK = "FailoverNetwork.zone.gptp.domain"
CAMERA = "CameraNetwork."
INGRESS = CAMERA + "zone.bridging.streamFilter.ingress."
SECONDS = 10**12


def expect(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def run(mode, example, ini, config, options):
    with tempfile.TemporaryDirectory() as output:
        command = [
            ROOT / "bin/rodas", f"--{mode}", "-u", "Cmdenv", "-f", ini,
            "-c", config, "-r", "0", f"--result-dir={output}", *options,
        ]
        subprocess.run(command, cwd=EXAMPLES / example, check=True, stdout=subprocess.DEVNULL)
        identifiers, vectors = {}, {}
        path = Path(output) / f"{config}-#0.vec"
        with path.open() as records:
            for line in records:
                fields = line.split()
                if fields and fields[0] == "vector":
                    _, index, module, signal, columns = fields
                    if columns == "ETV":
                        identifiers[index] = (module, signal)
                        vectors[module, signal] = []
                elif fields and fields[0] in identifiers:
                    index, _, time, value = fields
                    vectors[identifiers[index]].append((int(Decimal(time) * SECONDS), Decimal(value)))
        return vectors


def check_clock(mode, missed_intervals):
    script = (
        "<script>"
        "<at t='420ms'><set-channel-param src-module='grandmaster' "
        "src-gate='ethg$o[0]' par='disabled' value='true'/></at>"
        "<at t='770ms'><set-channel-param src-module='grandmaster' "
        "src-gate='ethg$o[0]' par='disabled' value='false'/></at>"
        "</script>"
    )
    vectors = run(mode, "backbone", "failover.ini", "ScriptedFailover", [
        f'--*.timingFault.script=xml("{script}")',
        f"--*.zone.gptp.domain[*].clockServo.syncReceiptTimeout={missed_intervals}",
    ])
    interval = 125 * MS
    # The fixture has 14.93 us between each master release and servo update.
    updates = [i * interval + 14_930_000 for i in range(1, 10)]
    primary_updates = updates[:3] + updates[6:]
    expiry = primary_updates[2] + missed_intervals * interval
    for domain, expected in enumerate((primary_updates, updates)):
        servo = f"{CLOCK}[{domain}].clockServo"
        expect(f"domain {domain} updates",
               [time for time, _ in vectors[servo, "syncOffset:vector"]], expected)
        expect(f"domain {domain} timeout",
               vectors[servo, "syncLost:vector"], [] if domain else [(expiry, 1)])
        expect(f"domain {domain} recovery",
               vectors[servo, "syncRestored:vector"], [] if domain else [(updates[6], 1)])
    print(f"Clock: {missed_intervals} missed intervals, expiry {expiry / MS:.8f} ms, "
          f"recovery {updates[6] / MS:.8f} ms", flush=True)


def check_gate(mode, edge_offset):
    opening = 54 * MS
    half_period = MS // 2
    # On this fixture link, transmission and propagation total 100.370 us.
    transit = 100_370_000
    start = opening + edge_offset - transit
    vectors = run(mode, "policing", "omnetpp.ini", "Boundary", [
        f"--*.burst.app[0].startTime={Decimal(start) / MS}ms",
        "--*.burst.app[0].stopTime=54.6ms",
        "--*.burst.app[0].sendInterval=500us",
    ])
    expect("camera releases", vectors[CAMERA + "burst.app[0]", "packetSent:vector(packetBytes)"],
           [(start, 1200), (start + half_period, 1200)])
    arrivals = [opening + edge_offset, opening + half_period + edge_offset]
    admitted, rejected = (arrivals if edge_offset > 0 else arrivals[::-1])
    length = 1228 * 8
    gate = INGRESS + "gateFilter[0]"
    expect("stream gate arrivals", vectors[gate, "incomingPacketLengths:vector"],
           [(time, length) for time in arrivals])
    expect("stream gate rejection", vectors[gate, "admissionDrop:vector"], [(rejected, 2)])
    expect("stream gate rejected length", vectors[gate, "droppedPacketLengths:vector"],
           [(rejected, length)])
    expect("admitted packet", vectors[INGRESS + "filter[0]", "outgoingPacketLengths:vector"],
           [(admitted, length)])
    receipts = vectors[CAMERA + "client.app[3].io", "packetReceived:vector(packetBytes)"]
    expect("receiver payloads", [size for _, size in receipts], [1200])
    if receipts[0][0] <= admitted:
        raise AssertionError(f"receiver packet preceded admission at {admitted} ps")
    print(f"Gate: {edge_offset:+} ps at both edges, admitted {admitted} ps, "
          f"rejected {rejected} ps", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    args = parser.parse_args()
    for intervals in (2, 3):
        check_clock(args.mode, intervals)
    for offset in (-1, 1):
        check_gate(args.mode, offset)


if __name__ == "__main__":
    main()
