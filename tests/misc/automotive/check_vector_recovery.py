# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check the IEEE 802.1CBdb forward window and recovery after a two-link gap."""
import argparse
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import tempfile

from check_redundancy import LINKS, ROOT, read_link, require


def wheel(sequence):
    # The first wheel event has session and sample ID 1, but R-tag sequence 0.
    return struct.pack("!HHIHHBBBBIIH", 0x1234, 0x8001, 18, 0, sequence + 1, 1, 1, 2, 0,
                       sequence + 1, 25000 + 10000 * sequence, 1250)


def check(mode, restore_ms, timeout_ms, arrivals, delivered, rogues, resets):
    # Lose the same updates on both paths. A surviving copy would close the gap.
    actions = "".join(
        f"<at t='{time}ms'><set-channel-param src-module='zone' src-gate='ethg$o[{gate}]' "
        f"par='disabled' value='{disabled}'/></at>"
        for time, disabled in ((30, "true"), (restore_ms, "false")) for gate in (0, 5)
    )
    merger = "--*.backbone.bridging.streamRelay.merger."
    with tempfile.TemporaryDirectory(dir=ROOT / "out") as folder:
        command = [
            ROOT / "bin/rodas", f"--{mode}", "-u", "Cmdenv", "-f", "zonal.ini", "-c", "Replication",
            "-r", "0", "--sim-time-limit=70ms", f"--result-dir={folder}",
            merger + 'typename="VectorStreamMerger"', merger + "historyLength=2",
            merger + f"resetTimeout={timeout_ms}ms", merger + "individualRecovery=false",
            "--*.backbone.numPcapRecorders=3", '--*.backbone.pcapRecorder[*].fileFormat="pcap"',
            f'--*.scenarioManager.script=xml("<script>{actions}</script>")',
        ]
        for index, port in enumerate((0, 2, 1)):
            prefix = f"--*.backbone.pcapRecorder[{index}]"
            command += [f'{prefix}.moduleNamePatterns="eth[{port}]"',
                        f'{prefix}.pcapFile="{folder}/{LINKS[index]}.pcap"']
        subprocess.run(command, cwd=ROOT / "examples/automotive/diagnostics", check=True, stdout=subprocess.DEVNULL)
        for link, vlan in zip(LINKS, (1, 2, None)):
            events, _ = read_link(Path(folder) / (link + ".pcap"), vlan)
            expected = arrivals if vlan else delivered
            require(len(events) == len(expected), (link, events))
            for (tag, payload, time), seq in zip(events, expected):
                require(tag == (seq if vlan else None) and payload == wheel(seq), (link, seq, tag, payload))
                # Keep every packet within its intended 1 ms observation window.
                start = Decimal(25 + 10 * seq) / 1000
                require(start <= time < start + Decimal("0.001"), (link, seq, time))

        scalars, = Path(folder).glob("*.sca")
        prefix = "scalar ZonalNetwork.backbone.bridging.streamRelay.merger "
        values = {line.split()[2]: int(line.split()[3]) for line in scalars.read_text().splitlines()
                  if line.startswith(prefix + "recovery") and ":last " in line}
        require(values["recoveryPassedPackets:last"] == len(delivered), values)
        require(values["recoveryRoguePackets:last"] == rogues, values)
        require(values["recoveryDiscardedPackets:last"] == len(delivered), values)  # one duplicate per pass
        require(values["recoveryResets:last"] == resets, values)  # includes initialization
        print(f"PASS restore={restore_ms}ms timeout={timeout_ms}ms delivered={delivered} rogues={rogues}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    mode = parser.parse_args().mode
    (ROOT / "out").mkdir(exist_ok=True)
    # H=2. The first surviving number is +H or +H+1 relative to sequence 0.
    check(mode, 40, 100, [0, 2, 3, 4], [0, 2, 3, 4], rogues=0, resets=1)
    check(mode, 50, 100, [0, 3, 4], [0], rogues=4, resets=1)
    # The 35 ms timeout falls between sequence 3 (30 ms later) and 4 (40 ms later).
    check(mode, 50, 35, [0, 3, 4], [0, 4], rogues=2, resets=2)
