# SPDX-License-Identifier: LGPL-3.0-or-later
"""Observe the two tagged paths and the client link in the zonal replication scenario."""

import argparse
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
LINKS = ("primary", "secondary", "client")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def read_link(path, vlan):
    events = []
    background = set()
    with path.open("rb") as stream:
        magic, _, _, _, _, _, link = struct.unpack("<IHHIIII", stream.read(24))
        require(magic in (0xa1b2c3d4, 0xa1b23c4d) and link == 1, "Ethernet pcap required")
        scale = Decimal(10**6 if magic == 0xa1b2c3d4 else 10**9)
        while record := stream.read(16):
            seconds, fraction, size, original = struct.unpack("<IIII", record)
            frame = stream.read(size)
            require(len(frame) == size == original and size >= 14, "truncated frame")
            tagged = frame[12:14] == b"\xf1\xc1"
            ip = 24 if tagged else 14
            if tagged:
                reserved, seq, tag, vid = struct.unpack_from("!HHHH", frame, 14)
                require(vlan and (reserved, tag, vid) == (0, 0x8100, vlan), "unexpected tags")
            if frame[ip - 2:ip] != b"\x08\x00":
                require(not tagged, "unexpected tagged protocol")
                continue
            if not tagged and frame[ip + 9] == 2:  # IGMP membership reports
                continue
            require(frame[ip] == 0x45 and frame[ip + 9] == 17, "unexpected IPv4 packet")
            src, dst, length = struct.unpack_from("!HHH", frame, ip + 20)
            require(8 <= length <= size - ip - 20, "UDP length")
            if dst == 30502:
                require(src == dst and tagged == bool(vlan), "wheel encapsulation")
                data = frame[ip + 28:ip + 20 + length]
                events.append((seq if tagged else None, data, seconds + fraction / scale))
            else:
                require(not tagged, "tagged background traffic")
                background.add(dst)
    return events, background


def check(mode, cuts=(), delayed=False):
    actions = "".join(f"""<at t='80ms'><set-channel-param src-module='zone' src-gate='ethg$o[{gate}]'
                          par='disabled' value='true'/></at>""" for gate in cuts)
    if delayed:
        actions += """<at t='20ms'><set-channel-param src-module='zone' src-gate='ethg$o[5]'
                      par='delay' value='12ms'/></at>"""
    with tempfile.TemporaryDirectory() as folder:
        command = [
            ROOT / "bin/rodas", f"--{mode}", "-u", "Cmdenv", "-f", "zonal.ini", "-c", "Replication",
            "-r", "0", f"--result-dir={folder}", '--*.backbone.numPcapRecorders=3',
            '--*.backbone.pcapRecorder[*].fileFormat="pcap"',
            f'--*.scenarioManager.script=xml("<script>{" ".join(actions.split())}</script>")',
        ]
        for index, port in enumerate((0, 2, 1)):
            prefix = f"--*.backbone.pcapRecorder[{index}]"
            command += [f'{prefix}.moduleNamePatterns="eth[{port}]"',
                        f'{prefix}.pcapFile="{folder}/{LINKS[index]}.pcap"']
        subprocess.run(command, cwd=ROOT / "examples/automotive/diagnostics", check=True, stdout=subprocess.DEVNULL)
        captures = [read_link(Path(folder) / (name + ".pcap"), vlan) for name, vlan in zip(LINKS, (1, 2, None))]
        counts = (6 if 0 in cuts else 13, 6 if 5 in cuts else 12 if delayed else 13, 6 if len(cuts) == 2 else 13)
        for link, (events, ports), count in zip(LINKS, captures, counts):
            require(len(events) == count, (link, len(events), count))
            if link == "secondary":
                require(not ports, (link, ports))
            else:
                require({1000, 1001} <= ports, (link, ports))
            for i, (seq, data, _) in enumerate(events):
                expected = struct.pack("!HHIHHBBBBIIH", 0x1234, 0x8001, 18, 0, i + 1, 1, 1, 2, 0,
                                       i + 1, 25000 + 10000 * i, 1250)
                require(data == expected and seq == (None if link == "client" else i), (link, i))
        if delayed:
            primary, secondary, client = [events for events, _ in captures]
            for i, (_, _, time) in enumerate(secondary):
                require(time - primary[i][2] > Decimal("0.011") and client[i + 1][2] < time, ("lag", i))
        print(f"PASS cut={cuts} delayed={delayed} primary/secondary/client={counts}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    mode = parser.parse_args().mode
    for cuts in ((), (5,), (0,), (0, 5)):
        check(mode, cuts)
    check(mode, delayed=True)
