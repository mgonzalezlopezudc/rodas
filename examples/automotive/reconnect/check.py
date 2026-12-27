# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check NAME reassignment and recovery of a broadcast transport session."""
from decimal import Decimal
from pathlib import Path
import re
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_communications import AUTO, Run, require

# Reference capture times are in microseconds on the 500 kbit/s fixture.
RECORDS = (bytes.fromhex("00ff64000301c8000402"), bytes.fromhex("00ff65000503c9000604"))
CLAIM = 0x98eeff00
BAM = 0x98ecff00
DATA = 0x98ebff00


def capture(path):
    data = path.read_bytes()
    endian = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}[data[:4]]
    require(struct.unpack_from(endian + "I", data, 20)[0] == 227, "SocketCAN link type")
    frames = []
    pos = 24
    while pos < len(data):
        sec, usec, captured, original = struct.unpack_from(endian + "4I", data, pos)
        require(usec < 1_000_000 and captured == original == 16, pos)
        identifier, length, payload = struct.unpack_from(">IB3x8s", data, pos + 16)
        require(length == 8, (pos, length))
        frames.append((sec * 1_000_000 + usec, identifier, payload))
        pos += 16 + captured
    return frames


def broadcasts(address, times):
    # Two complete announcements and records, then one incomplete transfer.
    for record, (announcement, first, last) in zip((*RECORDS, RECORDS[0]), times):
        yield announcement, BAM | address, bytes.fromhex("200a0002ffcafe00")
        yield first, DATA | address, b"\x01" + record[:7]
        if last is not None:
            yield last, DATA | address, b"\x02" + record[7:] + b"\xff" * 4


def verify(run, frames):
    require("Simulation time limit reached -- at t=0.5s" in run.log, "incomplete run")
    for frame in frames:
        require(not 215000 <= frame[0] < 300000, ("frame during disconnection", frame))
    expected = [
        (310, CLAIM | 0x80, (2).to_bytes(8, "little")),
        (5290, CLAIM | 0x80, (1).to_bytes(8, "little")),
        (5584, CLAIM | 0x81, (2).to_bytes(8, "little")),
        *broadcasts(0x81, ((120278, 130558, 140840), (161120, 171396, 181678), (201958, 212238, None))),
        (300284, CLAIM | 0x82, (2).to_bytes(8, "little")),
        *broadcasts(0x82, ((400282, 410562, 420846), (441130, 451406, 461688), (481972, 492252, None))),
    ]
    require(len(frames) == len(expected), ("frame count", len(frames)))
    for index, (seen, wanted) in enumerate(zip(frames, expected)):
        require(seen == wanted, ("frame", index, seen, wanted))

    # Join complete two-packet records to both application logs at reception.
    records = [(time, frames[i - 1][2][1:] + data[1:4]) for i, (time, identifier, data) in enumerate(frames)
               if identifier & 0xffffff00 == DATA and data[0] == 2]
    require(run.samples["source.app[0]", "dynamicAddress"] == [(0, 128), (0.00529, 129), (0.3, 130)], "claims")
    require(run.samples["source.app[0]", "transferFailed"] == [(0.215, 1)], "sender interruption")
    # Sender confirmations follow the receiver's valid-frame event by one nominal bit.
    require(run.samples["source.app[0]", "transferComplete"] ==
            [((time + 2) / 1_000_000, len(data)) for time, data in records], "sender completions")
    for node in ("target", "second"):
        require(run.samples[node + ".app[0]", "dynamicAddress"] == [(0.00031, 128), (0.005584, 129), (0.300284, 130)], node)
        require(run.samples[node + ".app[0]", "transferFailed"] == [(0.242238, 1)], node)
        require(run.samples[node + ".app[0]", "reassembled"] ==
                [(time / 1_000_000, len(data)) for time, data in records], (node, "reassembly times"))
        module = r"ReconnectNetwork\." + node + r"\.app\[0\]"
        logged = re.findall(r"^([^|\n]+)\|" + module + r"\|J1939 reassembled (\S+)$", run.log, re.MULTILINE)
        require([(Decimal(t) * 1_000_000, bytes.fromhex(payload)) for t, payload in logged] == records,
                (node, "captured and logged records differ", logged))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="rodas-reconnect-") as temp:
        base = Path(temp)
        run = Run(base, AUTO / "reconnect", "Interrupted")
        verify(run, capture(base / run.name / "reconnect.pcap"))
        print("NAME 2: 80 -> 81 -> 82, 20 ordered CAN frames, no capture from 215 to 300 ms, four records per listener")
