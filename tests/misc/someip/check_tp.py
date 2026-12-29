# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check all wheel event datagrams and the client's delivery count through 50 ms."""

import argparse
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def events(path):
    with path.open("rb") as stream:
        magic, _, _, _, _, _, link = struct.unpack("<IHHIIII", stream.read(24))
        require(magic in (0xa1b2c3d4, 0xa1b23c4d) and link == 1, "expected little-endian Ethernet pcap")
        while record := stream.read(16):
            _, _, size, original = struct.unpack("<IIII", record)
            frame = stream.read(size)
            require(len(frame) == size == original and size >= 34, "short capture")
            if frame[12:14] != b"\x08\x00" or frame[23] != 17:
                continue
            udp = 14 + (frame[14] & 15) * 4
            src, dst, length = struct.unpack_from("!HHH", frame, udp)
            if src == dst == 30490:
                continue
            require(src == dst == 30502 and udp + length <= size, "unexpected UDP envelope")
            data = frame[udp + 8:udp + length]
            service, method, count, client, session, version, interface, kind, code = struct.unpack_from("!HHIHHBBBB", data)
            require((service, method, count, client, version, interface, code) ==
                    (0x1234, 0x8001, len(data) - 8, 0, 1, 1, 0), "event header")
            if kind == 0x22:
                header, = struct.unpack_from("!I", data, 16)
                yield session, kind, header, len(data) - 20
            else:
                yield session, kind, None, len(data) - 16


def check(mode, config, capacity):
    with tempfile.TemporaryDirectory() as folder:
        capture = Path(folder) / "server.pcap"
        run = subprocess.run([
            ROOT / "bin/rodas", f"--{mode}", "-u", "Cmdenv", "-f", "events.ini", "-c", config,
            "-r", "0", "--sim-time-limit=50ms", f"--result-dir={folder}",
            '--**.checksumMode="computed"', '--**.fcsMode="computed"', '--*.server.numPcapRecorders=1',
            '--*.server.pcapRecorder[0].fileFormat="pcap"', f'--*.server.pcapRecorder[0].pcapFile="{capture}"',
            f"--*.client.app[0].tpMaxPayloadBytes={capacity}",
        ], cwd=ROOT / "examples/automotive/someip", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        require(run.returncode == 0, run.stdout[-2000:])
        layout = [(0x02, None, 10)] if config == "Events" else [
            (0x22, 1, 1392), (0x22, 1393, 1392), (0x22, 2784, 228)]
        expected = [(session, *piece) for session in (1, 2, 3) for piece in layout]
        observed = list(events(capture))
        require(observed == expected, (config, observed))
        scalar, = Path(folder).glob("*.sca")
        counts = [int(line.split()[-1]) for line in scalar.read_text().splitlines()
                  if line.startswith("scalar SomeIpNetwork.client.app[0] sampleAccepted:count ")]
        require(counts == [0 if config == "Telemetry" and capacity < 3012 else 3], (config, counts))
        print(f"PASS {config} capacity={capacity} packets={len(observed)} accepted={counts[0]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    mode = parser.parse_args().mode
    check(mode, "Events", 3011)
    check(mode, "Telemetry", 3012)
    check(mode, "Telemetry", 3011)
