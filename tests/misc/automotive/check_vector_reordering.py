# SPDX-License-Identifier: LGPL-3.0-or-later
"""Observe the lower edge of the IEEE 802.1CBdb vector recovery window."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from check_redundancy import LINKS, ROOT, read_link, require
from check_vector_recovery import wheel


def check(mode, delay, history, individual, output, duplicates, rogues, reordered):
    # Remove only sequence 1 on the primary path. Its delayed copy arrives
    # after primary 2 or 3, making it an unseen older number on shared recovery.
    actions = (
        f"<at t='20ms'><set-channel-param src-module='zone' src-gate='ethg$o[5]' par='delay' value='{delay}ms'/></at>"
        "<at t='30ms'><set-channel-param src-module='zone' src-gate='ethg$o[0]' par='disabled' value='true'/></at>"
        "<at t='40ms'><set-channel-param src-module='zone' src-gate='ethg$o[0]' par='disabled' value='false'/></at>"
    )
    merger = "--*.backbone.bridging.streamRelay.merger."
    with tempfile.TemporaryDirectory(dir=ROOT / "out") as folder:
        command = [
            ROOT / "bin/rodas", f"--{mode}", "-u", "Cmdenv", "-f", "zonal.ini", "-c", "Replication",
            "-r", "0", "--sim-time-limit=60ms", f"--result-dir={folder}",
            merger + 'typename="VectorStreamMerger"', merger + f"historyLength={history}",
            merger + "resetTimeout=100ms", merger + f"individualRecovery={str(individual).lower()}",
            "--*.backbone.numPcapRecorders=3", '--*.backbone.pcapRecorder[*].fileFormat="pcap"',
            f'--*.scenarioManager.script=xml("<script>{actions}</script>")',
        ]
        if individual:
            command.append(merger + 'recoveryMapping={primary:"a",secondary:"b"}')
        for index, port in enumerate((0, 2, 1)):
            prefix = f"--*.backbone.pcapRecorder[{index}]"
            command += [f'{prefix}.moduleNamePatterns="eth[{port}]"',
                        f'{prefix}.pcapFile="{folder}/{LINKS[index]}.pcap"']
        subprocess.run(command, cwd=ROOT / "examples/automotive/diagnostics", check=True, stdout=subprocess.DEVNULL)
        primary = [(0, 25), (2, 45), (3, 55)]
        secondary = [(i, 25 + delay + 10 * i) for i in range(3 if delay == 12 else 2)]
        for link, vlan, expected in zip(LINKS, (1, 2, None), (primary, secondary, output)):
            events, _ = read_link(Path(folder) / (link + ".pcap"), vlan)
            require(len(events) == len(expected), (link, events))
            for (tag, payload, time), (seq, ms) in zip(events, expected):
                require(tag == (seq if vlan else None) and payload == wheel(seq), (link, seq, tag, payload))
                require(ms <= time * 1000 < ms + 1, (link, seq, time))

        scalars, = Path(folder).glob("*.sca")
        prefix = "scalar ZonalNetwork.backbone.bridging.streamRelay.merger "
        values = {line.split()[2]: int(line.split()[3]) for line in scalars.read_text().splitlines()
                  if line.startswith(prefix + "recovery") and ":last " in line}
        for name, count in (("PassedPackets", len(output)), ("DiscardedPackets", duplicates),
                            ("RoguePackets", rogues), ("OutOfOrderPackets", reordered),
                            ("Resets", 2 if individual else 1)):
            require(values[f"recovery{name}:last"] == count, (name, count, values))
        print(f"PASS delay={delay}ms history={history} individual={individual} output={output}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    mode = parser.parse_args().mode
    (ROOT / "out").mkdir(exist_ok=True)
    # Both the forward jump from 0 to 2 and a late acceptance count as out of order.
    check(mode, 12, 2, False, [(0, 25), (2, 45), (1, 47), (3, 55)], 2, 0, 2)
    check(mode, 22, 2, False, [(0, 25), (2, 45), (3, 55)], 0, 2, 1)
    check(mode, 22, 3, False, [(0, 25), (2, 45), (3, 55), (1, 57)], 1, 0, 2)
    check(mode, 22, 2, True, [(0, 25), (2, 45), (0, 47), (3, 55), (1, 57)], 0, 0, 1)
