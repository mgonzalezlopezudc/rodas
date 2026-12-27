# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check NAME reassignment and recovery of a broadcast transport session."""
from collections import Counter
from pathlib import Path
import re
import struct
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_communications import AUTO, Run, require

with tempfile.TemporaryDirectory(prefix="rodas-reconnect-") as temp:
    base = Path(temp)
    run = Run(base, AUTO / "reconnect", "Interrupted")
    require(run.samples["source.app[0]", "dynamicAddress"] == [(0, 128), (0.00529, 129), (0.3, 130)], "claims")
    payloads = ["00ff64000301c8000402", "00ff65000503c9000604"] * 2
    for node in ("target", "second"):
        require(run.samples[node + ".app[0]", "dynamicAddress"] == [(0.00031, 128), (0.005584, 129), (0.300284, 130)], node)
        require(run.samples[node + ".app[0]", "transferFailed"] == [(0.242238, 1)], node)
        require(run.samples[node + ".app[0]", "reassembled"] == [(0.14084, 10), (0.181678, 10), (0.420846, 10), (0.461688, 10)], node)
        module = r"ReconnectNetwork\." + node + r"\.app\[0\]"
        require(re.findall(r"\|" + module + r"\|.*J1939 reassembled ([0-9a-f]+)", run.log) == payloads, node)
    require(run.samples["source.app[0]", "transferFailed"] == [(0.215, 1)], "sender interruption")
    require(len(run.samples["source.app[0]", "transferComplete"]) == 4, "completions")
    data = (base / run.name / "reconnect.pcap").read_bytes()
    endian = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}[data[:4]]
    require(struct.unpack_from(endian + "I", data, 20)[0] == 227, "link type")
    frames = []
    pos = 24
    while pos < len(data):
        _, _, captured, original = struct.unpack_from(endian + "4I", data, pos)
        require(captured == original == 16, pos)
        frames.append(struct.unpack_from(">IB3x8s", data, pos + 16))
        pos += 16 + captured
    require(pos == len(data), pos)
    counts = Counter(frames)
    for address in (0x81, 0x82):
        require(counts[0x98ecff00 | address, 8, bytes.fromhex("200a0002ffcafe00")] == 3, address)
        require(counts[0x98ebff00 | address, 8, bytes.fromhex("0100ff64000301c8")] == 2, address)
        require(counts[0x98ebff00 | address, 8, bytes.fromhex("02000402ffffffff")] == 1, address)
        require(counts[0x98ebff00 | address, 8, bytes.fromhex("0100ff65000503c9")] == 1, address)
        require(counts[0x98ebff00 | address, 8, bytes.fromhex("02000604ffffffff")] == 1, address)
    for address in (0x80, 0x81, 0x82):
        require((0x98eeff00 | address, 8, b"\x02" + b"\x00" * 7) in frames, address)
    require((0x98eeff80, 8, b"\x01" + b"\x00" * 7) in frames, "conflict")
    print("NAME 2: 80 -> 81 -> 82; two records, interruption, two records at both listeners")
