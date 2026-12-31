# SPDX-License-Identifier: LGPL-3.0-or-later
"""Record the wheel message sequence on both paths and after merging."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "misc/automotive"))
from check_redundancy import LINKS, ROOT, read_link


def capture(folder, history, delay):
    script = ("<script><at t='20ms'><set-channel-param src-module='zone' src-gate='ethg$o[5]' "
              f"par='delay' value='{delay}ms'/></at></script>")
    command = [
        ROOT / "bin/rodas", "--release", "-u", "Cmdenv", "-f", "zonal.ini", "-c", "Replication",
        "-r", "0", f"--result-dir={folder}", "--*.backbone.numPcapRecorders=3",
        '--*.backbone.pcapRecorder[*].fileFormat="pcap"', f'--*.scenarioManager.script=xml("{script}")',
        f"--*.backbone.bridging.streamRelay.merger.bufferSize={history}",
    ]
    for index, port in enumerate((0, 2, 1)):
        prefix = f"--*.backbone.pcapRecorder[{index}]"
        command += [f'{prefix}.moduleNamePatterns="eth[{port}]"',
                    f'{prefix}.pcapFile="{folder}/{LINKS[index]}.pcap"']
    subprocess.run(command, cwd=ROOT / "examples/automotive/diagnostics", check=True, stdout=subprocess.DEVNULL)
    for name, vlan in zip(LINKS, (1, 2, None), strict=True):
        events, _ = read_link(folder / (name + ".pcap"), vlan)
        yield " ".join(str(int.from_bytes(data[16:20], "big")) for _, data, _ in events)


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["history", "delay_ms", *LINKS])
    for delay in (12, 22):
        for history in (1, 2, 3, 32):
            with tempfile.TemporaryDirectory() as folder:
                writer.writerow([history, delay, *capture(Path(folder), history, delay)])


if __name__ == "__main__":
    main()
