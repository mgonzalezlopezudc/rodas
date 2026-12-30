# SPDX-License-Identifier: LGPL-3.0-or-later
"""Replay a captured Ethernet frame through an ideal tap and an independent ngspice circuit."""
from bisect import bisect_left
from pathlib import Path
import math
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "python"))
from rodas.automotive.t1s import Segment, data_bits, encode, recover


def circuit(folder, drive, resistance):
    # A matched 100 ohm source needs twice the desired incident voltage.
    # Launch after 80 ns of silence and slew over 0.1 ns at each edge.
    edges = []
    previous = 0
    for i, level in enumerate(drive):
        if level != previous:
            edges.append(f"+ {80+i}n {2*previous} {80+i}.1n {2*level}")
            previous = level
    netlist = f"""Ideal three-arm differential equivalent
Vdata source 0 PWL(0 0
{chr(10).join(edges)}
+ )
Rsource source launch 100
Tsource launch 0 junction 0 Z0=100 TD=20n REL=10 ABS=10
Treceiver junction 0 receiver 0 Z0=100 TD=40n REL=10 ABS=10
Tstub junction 0 tap 0 Z0=100 TD=10n REL=10 ABS=10
Rreceiver receiver 0 100
Rstub tap 0 {resistance}
.control
set wr_singlescale
set numdgt=12
tran 1n {140+len(drive)}n 0 0.5n
wrdata volts.txt v(junction) v(receiver) v(tap)
quit
.endc
.end
"""
    (folder / "tap.cir").write_text(netlist)
    (folder / "volts.txt").unlink(missing_ok=True)
    subprocess.run(["ngspice", "-n", "-b", "tap.cir"], cwd=folder, check=True, stdout=subprocess.DEVNULL)
    rows = [tuple(map(float, line.split())) for line in (folder / "volts.txt").read_text().splitlines()]
    times = [row[0]*1e9 - 80 for row in rows]
    if not all(math.isfinite(x) for x in times) or times != sorted(times):
        raise AssertionError("Invalid circuit time axis")
    return times, rows


def compare(folder, payload, load, resistance):
    bits = data_bits(payload)
    drive = encode(bits, 1)
    if len(bits) != 640 or len(drive) != 51200:
        raise AssertionError("Unexpected frame duration")
    model = Segment(load_ohm=load).propagate(drive, 1)
    times, rows = circuit(folder, drive, resistance)
    peak = 0
    for node, (samples, start) in enumerate(zip(model, (20, 60, 30), strict=True), 1):
        for t in range(start+5, start+len(drive), 10):
            i = bisect_left(times, t)
            if i == len(times) or not 0 <= times[i]-t <= 1.01:
                raise AssertionError((node, t))
            error = abs(samples[t] - rows[i][node])
            if not math.isfinite(error) or error > 1e-5:
                raise AssertionError((load, node, t, samples[t], rows[i]))
            peak = max(peak, error)
    if recover(model[1], 1, 60, len(bits)) != bits:
        raise AssertionError("Recovered bits differ")
    print("PASS", resistance, "ohm, maximum sampled difference", peak, "V")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        subprocess.run(["rodas", "--release", "-u", "Cmdenv", "-c", "FourOpportunities", "-r", "0",
                        f"--result-dir={folder}"], cwd=HERE, check=True, stdout=subprocess.DEVNULL)
        capture = (folder / "received-ethernet.pcap").read_bytes()
        if (capture[:4] != bytes.fromhex("d4c3b2a1") or int.from_bytes(capture[20:24], "little") != 1
                or struct.unpack_from("<II", capture, 32) != (64, 64)):
            raise AssertionError("Expected complete Ethernet PCAP record")
        frame = capture[40:104]
        if len(frame) != 64 or frame[12:22] != b"\x86\xf0" + b"\xaa"*8:
            raise AssertionError("Unexpected first frame")
        compare(folder, frame, 100, 100)
        compare(folder, frame, math.inf, 1e12)


if __name__ == "__main__":
    main()
