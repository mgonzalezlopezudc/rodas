# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check the sender's reserved freshness fence across an ECU crash."""
from pathlib import Path
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_communications import AUTO, Run, require


def freshness_values(path):
    data = path.read_bytes()
    require(data[:4] == b"\xd4\xc3\xb2\xa1" and int.from_bytes(data[20:24], "little") == 227,
            "expected little-endian SocketCAN capture")
    values, pos = [], 24
    while pos < len(data):
        _, _, captured, original = struct.unpack_from("<IIII", data, pos)
        require(captured == original == 72, "incomplete CAN FD frame")
        ident, size, flags = struct.unpack_from(">IBB", data, pos + 16)
        require(ident == 0x100 and size == 12 and flags == 5, (ident, size, flags))
        values.append(data[pos + 24 + 8])
        pos += 16 + captured
    require(pos == len(data), "incomplete pcap")
    return values


def main():
    with tempfile.TemporaryDirectory(prefix="rodas-freshness-") as temp:
        base = Path(temp)
        run = Run(base, AUTO / "authentication", "ReservedFreshnessRestart")
        values = freshness_values(base / run.name / "can.pcap")
        require(values == [1, 2, 3, 4, 5, 9, 10, 11, 12], values)
        require(run.values("sink", "authenticationResult") == [0] * 9, "authentication failure")
        require(run.values("sink", "brakeSerial") == list(range(1, 10)), "missing accepted command")
        print("Freshness advances past the reserved fence after the configured crash")


if __name__ == "__main__":
    main()
