# SPDX-License-Identifier: LGPL-3.0-or-later
"""Observe indexed bridge paths, serialized VLAN tags and multicast membership."""
from pathlib import Path
import struct
import subprocess
import tempfile

from scale import configuration

HERE = Path(__file__).resolve().parent


def run(folder, ini, name, *options):
    result = subprocess.run(["rodas", "--release", "-u", "Cmdenv", "-f", str(ini), "-c", name, "-r", "0",
                             f"--result-dir={folder}", *options], cwd=HERE, capture_output=True, text=True, check=True)
    if "Simulation time limit reached" not in result.stdout:
        raise AssertionError(result.stdout[-2000:])


def frames(path):
    data = path.read_bytes()
    if data[:4] != bytes.fromhex("d4c3b2a1") or int.from_bytes(data[20:24], "little") != 1:
        raise AssertionError(path)
    offset = 24
    while offset < len(data):
        sec, us, size, original = struct.unpack_from("<IIII", data, offset)
        offset += 16
        frame = data[offset:offset+size]
        if len(frame) != size or original != size:
            raise AssertionError(path)
        yield sec * 1000000 + us, frame
        offset += size


def equal(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))


def streams(ports, count):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        ini = folder / "streams.ini"
        ini.write_text("\n".join(configuration(ports, count)) + "\n")
        run(folder, ini, "Streams")
        ids, vectors = {}, {}
        with (folder / "Streams-#0.vec").open() as records:
            for line in records:
                f = line.split()
                if line.startswith("vector "):
                    ids[f[1]] = (f[2], f[3])
                    vectors[ids[f[1]]] = []
                elif f and f[0] in ids:
                    vectors[ids[f[0]]].append(float(f[3]))
        for i in range(count):
            gate = f"RegistrationNetwork.switch.bridging.streamFilter.ingress.gateFilter[{i}]"
            for signal in ("incomingPacketLengths", "outgoingPacketLengths"):
                equal(vectors[gate, signal + ":vector"], [8 * (i + 37 + 28)])
            equal(vectors[f"RegistrationNetwork.server.app[{i}].io", "packetReceived:vector(packetBytes)"], [i + 37])
        print("PASS bridge", ports, count)


def tagged():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        run(folder, "tagged.ini", "Tagged")
        for port in ("client", "server"):
            tags = []
            for _, packet in frames(folder / (port + ".pcap")):
                equal(packet[12:14], b"\x81\x00")
                equal(packet[16:18], b"\x08\x00")
                equal(packet[27], 17)
                tags.append((int.from_bytes(packet[40:42], "big"), int.from_bytes(packet[14:16], "big"), len(packet)))
            equal(sorted(tags), [(1000, 0xc00a, 150), (2000, 0xe00a, 160)])
        print("PASS tagged")


def listeners(reverse):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        args = ['--*.registration[0].port="eth2"', '--*.registration[1].port="eth1"'] if reverse else []
        run(folder, "omnetpp.ini", "Listeners", *args)
        packets = {}
        for port in ("input", "server", "listener"):
            records = list(frames(folder / (port + ".pcap")))
            for _, frame in records:
                equal(frame[:6], bytes.fromhex("01005e010203"))
                equal(frame[30:34], bytes([239, 1, 2, 3]))
                equal(int.from_bytes(frame[36:38], "big"), 4000)
            packets[port] = [frame for _, frame in records]
            equal([t // 1000 for t, _ in records], [1 + int.from_bytes(f[18:20], "big") for _, f in records])
        incoming = packets["input"]
        equal([int.from_bytes(f[18:20], "big") for f in incoming], [0, 1, 2])
        first, second = ("listener", "server") if reverse else ("server", "listener")
        equal(packets[first], incoming)
        equal(packets[second], [incoming[0], incoming[2]])
        print("PASS multicast", reverse)


if __name__ == "__main__":
    tagged()
    listeners(False)
    listeners(True)
    streams(5, 192)
    streams(10, 256)
