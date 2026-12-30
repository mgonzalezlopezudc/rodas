# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare Classical TP captures with Linux CAN_J1939 and observe buffered MAC delivery."""
from decimal import Decimal as D
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile

from check_abort import HERE, capture, require

LENGTHS = (8, 9, 14, 15, 112, 1785)


def linux(length):
    # Use a new isolated vcan0. A raw sender is needed for the invalid short RTS.
    with socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW) as trace, \
            socket.socket(socket.AF_CAN, socket.SOCK_DGRAM, socket.CAN_J1939) as rx:
        trace.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1048576)
        trace.bind(("vcan0",))
        trace.settimeout(.2)
        rx.bind(("vcan0", 0, 0xef00, 0x20))
        rx.settimeout(4)
        if length == 8:
            with socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW) as raw:
                raw.bind(("vcan0",))
                raw.send(struct.pack("=IB3x8s", 0x98ec2080, 8, bytes.fromhex("100800020200ef00")))
        else:
            with socket.socket(socket.AF_CAN, socket.SOCK_DGRAM, socket.CAN_J1939) as tx:
                tx.bind(("vcan0", 0, 0x40000, 0x80))
                tx.settimeout(4)
                data = bytes(i % 256 for i in range(length))
                tx.sendto(data, ("vcan0", 0, 0xef00, 0x20))
                require(rx.recv(1785) == data, length)
        frames = []
        while True:
            try:
                ident, size, payload = struct.unpack("=IB3x8s", trace.recv(16))
            except TimeoutError:
                return frames
            require(size == 8, size)
            frames.append((ident, payload.hex()))


def check(length, reference):
    with tempfile.TemporaryDirectory() as output:
        config = "ShortRequest" if length == 8 else "PeerTransfer"
        command = ["rodas", "--release", "-u", "Cmdenv", "-f", "peer29.ini", "-c", config,
                   "-r", "0", f"--result-dir={output}"]
        if length > 8:
            command.append(f"--*.source.app[0].payloadLength={length}B")
        result = subprocess.run(command, cwd=HERE, capture_output=True, text=True, check=True)
        require("Simulation time limit reached -- at t=0.18s" in result.stdout, length)
        frames = capture(Path(output) / "transport.pcap")
        require([(i, data) for _, i, data in frames] == reference, (length, frames))
        ids, samples = {}, {}
        for line in (Path(output) / f"{config}-#0.vec").read_text().splitlines():
            fields = line.split()
            if line.startswith("vector "):
                key = (fields[2].partition(".")[2], fields[3].partition(":")[0])
                ids[fields[1]] = key
                samples[key] = []
            elif fields and fields[0] in ids:
                samples[ids[fields[0]]].append((D(fields[2]) * 10**6, D(fields[3])))
        reassembled = samples["target.app[0]", "reassembled"]
        if length == 8:
            require(not reassembled and reference[-1] == (0x98ec8020, "ff05ffffff00ef00"), frames)
            require(len(samples["target.app[0]", "transferFailed"]) == 1, samples)
        else:
            require([v for t, v in reassembled] == [length], reassembled)
            require([v for t, v in samples["source.app[0]", "transferComplete"]] == [length], length)
        mac = "target.can[0].mac"
        arrivals = samples[mac, "canRxTimestamp"]
        deliveries = samples[mac, "canIndicationTimestamp"]
        expected = [t for t, i, data in frames if i in (0x98ec2080, 0x98eb2080)]
        require([t for t, _ in arrivals] == expected, arrivals)
        require([t for t, _ in deliveries] == [t + 50 for t in expected], deliveries)
        for t, value in arrivals + deliveries:
            require(abs(value * 10**6 - t - 200) <= D("0.000001"), (t, value))
        residence = samples[mac, "canReceiveResidenceTime"]
        require([t for t, _ in residence] == [t for t, _ in deliveries], residence)
        require(all(abs(v * 10**6 - 50) <= D("0.000001") for t, v in residence), residence)
        print("PASS", length, len(frames))


if __name__ == "__main__":
    require(sys.argv[1:] in ([], ["--linux"]), sys.argv)
    records = {n: [] for n in LENGTHS}
    for line in (HERE / "linux-29.txt").read_text().splitlines():
        size, ident, data = line.split()
        records[int(size)].append((int(ident, 16), data))
    for n in LENGTHS:
        require(len(records[n]) == (2 if n == 8 else 3 + (n + 6) // 7), n)
        if "--linux" in sys.argv:
            require(linux(n) == records[n], n)
        check(n, records[n])
