# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare protected wheel telemetry with sender segmentation enabled and disabled."""

import argparse
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def expected_packets():
    # Fixed Profile 04 vectors for this scenario. The TP check does not evaluate the CRC algorithm.
    for session, crc in enumerate((0x28f232df, 0x0d9587f8, 0xaf880a3e), 1):
        timestamp = 15000 + session * 10000
        protected = struct.pack("!HHIIIIH", 3020, session - 1, 0x0a0b0c0d, crc,
                                session, timestamp, 1250) + bytes(2990)
        for offset, size, tp in [(0, 1392, 1), (1392, 1392, 1393), (2784, 228, 2784)]:
            yield (struct.pack("!HHIHHBBBBI", 0x1234, 0x8001, size + 12, 0, session, 1, 1, 0x22, 0, tp)
                   + protected[offset:offset + size])


def capture(path):
    discovery = 0
    events = []
    with path.open("rb") as stream:
        magic, _, _, _, _, _, link = struct.unpack("<IHHIIII", stream.read(24))
        require(magic in (0xa1b2c3d4, 0xa1b23c4d) and link == 1, "expected Ethernet pcap")
        while record := stream.read(16):
            _, _, size, original = struct.unpack("<IIII", record)
            frame = stream.read(size)
            require(len(frame) == size == original and size >= 34, "short frame")
            if frame[12:14] != b"\x08\x00" or frame[23] != 17:
                continue
            require(frame[14] == 0x45 and not (int.from_bytes(frame[20:22]) & 0x3fff), "fragment or IP options")
            src, dst, length = struct.unpack_from("!HHH", frame, 34)
            require(8 <= length <= size - 34 and length + 20 == int.from_bytes(frame[16:18]), "UDP length")
            if src == dst == 30490:
                discovery += 1
            else:
                require(src == dst == 30502, "unexpected UDP port")
                events.append(frame[42:34 + length])
    require(discovery > 0, "missing discovery traffic")
    return events


def vectors(path):
    signals = {}
    values = {}
    for line in path.read_text().splitlines():
        fields = line.split()
        if fields[:1] == ["vector"]:
            signals[fields[1]] = (fields[2], fields[3])
        elif fields and fields[0] in signals:
            values.setdefault(signals[fields[0]], []).append((Decimal(fields[2]), Decimal(fields[3])))
    return values


def check(mode, enabled):
    with tempfile.TemporaryDirectory() as folder:
        trace = Path(folder) / "server.pcap"
        subprocess.run([
            ROOT / "bin/rodas", f"--{mode}", "-u", "Cmdenv", "-f", "events.ini", "-c", "Telemetry",
            "-r", "0", "--sim-time-limit=50ms", f"--result-dir={folder}",
            '--**.checksumMode="computed"', '--**.fcsMode="computed"', '--*.server.numPcapRecorders=1',
            '--*.server.pcapRecorder[0].fileFormat="pcap"', f'--*.server.pcapRecorder[0].pcapFile="{trace}"',
            "--*.client.app[0].tpMaxPayloadBytes=3012",
            f"--*.server.app[0].tpSegmentationEnabled={str(enabled).lower()}",
        ], cwd=ROOT / "examples/automotive/someip", check=True, stdout=subprocess.DEVNULL)
        packets = capture(trace)
        expected = list(expected_packets()) if enabled else []
        require(len(packets) == len(expected), ("packet count", len(packets)))
        for index, (packet, wanted) in enumerate(zip(packets, expected)):
            require(packet == wanted, ("packet mismatch", index, packet[:40].hex()))
        vector, = Path(folder).glob("*.vec")
        values = vectors(vector)
        server = "SomeIpNetwork.server.app[0]"
        client = "SomeIpNetwork.client.app[0]"
        times = [Decimal(t) / 1000 for t in (25, 35, 45)]
        require(values[server, "sampleCreated:vector"] == list(zip(times, [1, 2, 3])), "source")
        require(values[server, "subscriptionCount:vector"] == [(t, 1) for t in times], "subscription")
        rejects = values.get((server, "tpRejectedBytes:vector"), [])
        require(rejects == ([] if enabled else [(t, 3012) for t in times]), "policy rejects")
        accepted = [value for _, value in values.get((client, "sampleAccepted:vector"), [])]
        require(accepted == ([1, 2, 3] if enabled else []), ("delivery", accepted))
        print(f"PASS enabled={enabled} packets={len(packets)} rejected={len(rejects)} accepted={accepted}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    mode = parser.parse_args().mode
    for enabled in (True, False):
        check(mode, enabled)
