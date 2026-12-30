# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare Classical diagnostic broadcasts and observe two competing NAME orders."""
import re
import socket
import struct
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_communications import Run, require

# Literal application inputs to the independent Linux transport.
REPORTS = ["00ffffffff7fffff", "00ff00002100ffffff7f", "00ffffff020100008402"]


def linux(payload):
    with socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW) as trace, \
            socket.socket(socket.AF_CAN, socket.SOCK_DGRAM, socket.CAN_J1939) as tx, \
            socket.socket(socket.AF_CAN, socket.SOCK_DGRAM, socket.CAN_J1939) as rx:
        trace.bind(("vcan0",))
        trace.settimeout(.2)
        for endpoint in (tx, rx):
            endpoint.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            endpoint.settimeout(4)
        rx.bind(("vcan0", 0, 0xfeca, 0x20))
        tx.bind(("vcan0", 0, 0x40000, 0x80))
        tx.sendto(payload, ("vcan0", 0, 0xfeca, 0xff))
        require(rx.recv(1785) == payload, payload)
        frames = []
        while True:
            try:
                ident, size, data = struct.unpack("=IB3x8s", trace.recv(16))
            except TimeoutError:
                return frames
            require(size == 8, size)
            frames.append((ident, data.hex()))


def capture(folder):
    data = (folder / "trailer.pcap").read_bytes()
    require(data[:4] == bytes.fromhex("d4c3b2a1") and int.from_bytes(data[20:24], "little") == 227, folder)
    frames = []
    pos = 24
    while pos < len(data):
        _, _, captured, original = struct.unpack_from("<IIII", data, pos)
        ident, size, payload = struct.unpack_from(">IB3x8s", data, pos + 16)
        require(captured == original == 16, captured)
        if ident & 0x80000000:
            require(size == 8, size)
            frames.append((ident, payload.hex()))
        pos += 32
    return frames


def claims(base, lower):
    run = Run(base, HERE, "LowerName" if lower else "Claim", "peer30.ini")
    target, second = (128, 131) if lower else (129, 128)
    expected = [(130, 3), (128, 256 if lower else 1), (128, 2)]
    expected += [(131, 256), (128, 2)] if lower else [(128, 1), (129, 2), (129, 2)]
    frames = capture(base / run.name)
    require(frames == [(0x98eeff00 | sa, name.to_bytes(8, "little").hex()) for sa, name in expected] +
            [(0x98ef0082 | (target << 8), "aa"*8)], frames)
    for node, addresses, delivered in (("second", [second], []), ("target", [target, target], [130])):
        require(run.values(node + ".app[0]", "claimedAddress") == addresses, node)
        require(run.values(node + ".app[0]", "directedDelivery") == delivered, node)
    print("PASS NAME", lower)


def diagnostics(base, live):
    records = [[] for _ in REPORTS]
    for row in (HERE / "linux-30.txt").read_text().splitlines():
        index, ident, data = row.split()
        records[int(index)].append((int(ident, 16), data))
    require(list(map(len, records)) == [1, 3, 3], records)
    if live:
        for report, reference in zip(REPORTS, records):
            require(linux(bytes.fromhex(report)) == reference, report)
    single = Run(base, HERE, "HighSpn", "peer30.ini")
    multiple = Run(base, HERE, "TwoReports", "peer30.ini")
    for run, expected in ((single, records[0]), (multiple, records[1] + records[2])):
        frames = capture(base / run.name)
        require(frames == expected, frames)
    for node in ("second", "target"):
        prefix = rf"\|TrailerNetwork\.{node}\.app\[0\]\|"
        require(single.values(node + ".app[0]", "dm1Received") == [524287], node)
        require(re.findall(prefix + r"Single DM1 lamps=0,255 dtc=(\S+)", single.log) == ["524287:31:127"], node)
        require(re.findall(prefix + r"J1939 reassembled ([0-9a-f]+)", multiple.log) == REPORTS[1:], node)
    print("PASS diagnostic broadcasts")


if __name__ == "__main__":
    require(sys.argv[1:] in ([], ["--linux"]), sys.argv)
    with tempfile.TemporaryDirectory() as tmp:
        claims(Path(tmp), False)
        claims(Path(tmp), True)
        diagnostics(Path(tmp), "--linux" in sys.argv)
