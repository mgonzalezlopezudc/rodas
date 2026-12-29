# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check optional vehicle profiles from packet captures and endpoint vectors."""
import argparse
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile

from Cryptodome.Cipher import AES
from Cryptodome.Hash import CMAC

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "examples/automotive"
BRAKE = runpy.run_path(str(EXAMPLES / "authentication/check.py"))


def expect(actual, expected):
    if actual != expected:
        raise ValueError(f"{actual!r} != {expected!r}")


def nm_frames(path, udp):
    data = path.read_bytes()
    expect(data[:4], bytes.fromhex("d4c3b2a1"))
    expect(struct.unpack_from("<I", data, 20)[0], 1 if udp else 227)
    pos = 24
    while pos < len(data):
        size, original = struct.unpack_from("<II", data, pos + 8)
        frame = data[pos + 16:pos + 16 + size]
        expect((len(frame), size), (original, original))
        pos += 16 + size
        if udp:
            if frame[12:15] != b"\x08\x00\x45" or frame[23] != 17:
                continue
            expect(struct.unpack_from(">HHH", frame, 34), (30490, 30490, 16))
            yield frame[42:50]
        else:
            ident, length, payload = struct.unpack(">IB3x8s", frame)
            if ident in (0x600, 0x601):
                expect((length, payload[0]), (8, ident - 0x600 + 16))
                yield payload


def network(folder, vectors, udp, cluster, awake):
    source, peer, state = ("gateway", "peer", "udpState") if udp else ("body", "lock", "nmState")
    local = vectors[f"{source}.app[0].{state}"]
    remote = vectors[f"{peer}.app[0].{state}"]
    expect([v for t, v in local], [0, 1, 2, 1, 3, 4, 0])
    expect(local[3][0], 0.042 if udp else 0.024)
    expect([v for t, v in remote], [0, 1, 3, 1, 3, 4, 0] if awake else [0])
    if awake and not local[3][0] < remote[3][0] < local[3][0] + 0.001:
        raise ValueError(remote)
    frames = list(nm_frames(folder / ("gateway.pcap" if udp else "management.pcap"), udp))
    pni = 0x40 if cluster else 0
    normal = bytes([16, pni | 16, cluster]) + bytes(5)
    repeat = bytes([16, pni | 17, cluster]) + bytes(5)
    reply = bytes([17, pni, cluster]) + bytes(5)
    expect([p for p in frames if p[0] == 16], [normal] * 5 + [repeat] * 4)
    expect([p for p in frames if p[0] != 16], [reply] * (8 if awake else 0))


def security(folder, vectors, config):
    expected = []
    for i, ms in enumerate(BRAKE["RELEASES"]):
        cancel = i in (2, 8)
        unit = struct.pack(">BIHB", i + 1, ms, 0 if cancel else 1000, 128 if cancel else 45)
        start = 16 if config in ("KeyChange", "KeyMismatch") and ms >= 135 else 0
        mac = CMAC.new(bytes(range(start, start + 16)), ciphermod=AES)
        mac.update(bytes.fromhex("3210") + unit + (256 + i).to_bytes(4, "big"))
        expected.append(unit + bytes([i]) + mac.digest()[:3])
    expect(BRAKE["captured"](folder / "can.pcap"), expected)
    results = {"LaggingReceiver": [1] + [2] * 8, "KeyMismatch": [0] * 5 + [2] * 4}
    decisions = results.get(config, [0] * 9)
    expect([v for t, v in vectors["sink.authenticationResult"]], decisions)
    expect([v for t, v in vectors["sink.brakeSerial"]], list(range(1, decisions.count(0) + 1)))


def roadwork(vectors, config):
    for car in ("east", "west"):
        expect([v for t, v in vectors[car + ".advice.accepted"]], [0, 0, 1])
    limits = [6.11, 3.89, -1] if config == "StandardIvim" else [6, 4, -1]
    expect([v for t, v in vectors["east.advice.activeLimit"]], limits)
    expect(vectors["west.advice.activeLimit"], [])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    args = parser.parse_args()
    for example, configs in (("management", ["RepeatDetection", "ClusterWake"]),
                             ("recovery", ["UdpRepeat", "UdpCluster"]),
                             ("authentication", ["LaggingReceiver", "TrustedSync", "KeyChange", "KeyMismatch"]),
                             ("ivim", ["Cancellation", "StandardIvim"])):
        for config in configs:
            cases = [(1, 2), (1, 1), (0, 2)] if "Cluster" in config else [(0, 0)]
            for cluster, mask in cases:
                print(example, config, cluster, mask, flush=True)
                with tempfile.TemporaryDirectory() as temp:
                    folder = Path(temp)
                    udp = example == "recovery"
                    options = []
                    if udp:
                        options = ["--*.gateway.numPcapRecorders=1", '--*.gateway.pcapRecorder[0].fileFormat="pcap"',
                                   f'--*.gateway.pcapRecorder[0].pcapFile="{folder}/gateway.pcap"',
                                   '--**.checksumMode="computed"', '--**.fcsMode="computed"']
                    if mask:
                        sender, listener = ("gateway", "peer") if udp else ("body", "lock")
                        options.extend([f"--*.{sender}.app[0].nmClusters={cluster}",
                                        f"--*.{listener}.app[0].nmClusters={mask}"])
                    command = [ROOT / "bin/rodas", "--" + args.mode, "-u", "Cmdenv", "-c", config,
                               "-r", "0", f"--result-dir={folder}", *options]
                    subprocess.run(command, cwd=EXAMPLES / example, check=True, stdout=subprocess.DEVNULL)
                    vectors = BRAKE["vectors"](folder)
                    if example == "authentication":
                        security(folder, vectors, config)
                    elif example == "ivim":
                        roadwork(vectors, config)
                    else:
                        network(folder, vectors, udp, cluster, mask == cluster)


if __name__ == "__main__":
    main()
