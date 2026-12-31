# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare cycle starts in simulator time on three dual-channel nodes."""
import csv
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]


def measure(ppm):
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([ROOT / "bin/rodas", "--release", "-u", "Cmdenv", "-c", "MixedDualChannel",
                        "-r", "0", f"--result-dir={folder}", f"--*.node[0].clock.oscillator.driftRate={-ppm}ppm",
                        f"--*.node[1].clock.oscillator.driftRate={ppm}ppm"],
                       cwd=ROOT / "examples/flexray", check=True, stdout=subprocess.DEVNULL)
        vectors = next(Path(folder).glob("*.vec")).read_text().splitlines()
    ids = {fields[1]: (fields[2], fields[3]) for line in vectors
           if (fields := line.split()) and fields[0] == "vector"}
    cycles = {}
    frames = [set(), set()]
    for line in vectors:
        fields = line.split()
        if not fields or fields[0] not in ids:
            continue
        module, signal = ids[fields[0]]
        time = Decimal(fields[2]) * 10**9
        if signal == "cycleStarted:vector":
            cycles.setdefault(int(fields[3]), {})[module.split(".")[1]] = time
        if signal == "frameTransmissionStarted:vector" and ".node[0]." in module and fields[3] == "1":
            frames[int(module.endswith("phyB"))].add(time)
    for cycle, nodes in sorted(cycles.items()):
        if len(nodes) == 3:
            times = [nodes[f"node[{i}]"] for i in range(3)]
            yield [ppm, cycle, *times, max(times) - min(times),
                   *(min((t - times[0] for t in channel if 0 <= t - times[0] < 5000000), default="")
                     for channel in frames)]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["opposed_ppm", "cycle", "start0_ns", "start1_ns", "start2_ns", "spread_ns",
                     "slot1_A_from_start0_ns", "slot1_B_from_start0_ns"])
    for rate in (0, 100, -100, 200):
        writer.writerows(measure(rate))
