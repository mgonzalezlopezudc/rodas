# SPDX-License-Identifier: LGPL-3.0-or-later
"""Observe directed connection aborts, buffered reception and two local clocks."""
from decimal import Decimal as D
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
FORWARD, BACK, DATA = 0x98ec2080, 0x98ec8020, 0x98eb2080


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def capture(path):
    raw = path.read_bytes()
    require(raw[:4] == bytes.fromhex("d4c3b2a1") and int.from_bytes(raw[20:24], "little") == 227, path)
    frames = []
    for pos in range(24, len(raw), 32):
        sec, us, size, original = struct.unpack_from("<IIII", raw, pos)
        frame = raw[pos+16:pos+32]
        require(size == original == len(frame) == 16 and frame[4] == 8, pos)
        frames.append((sec * 10**6 + us, int.from_bytes(frame[:4], 'big'), frame[8:].hex()))
    return frames


def check(name):
    with tempfile.TemporaryDirectory() as output:
        result = subprocess.run(["rodas", "--release", "-u", "Cmdenv", "-f", "abort.ini",
                                 "-c", name, "-r", "0", f"--result-dir={output}"],
                                cwd=HERE, capture_output=True, check=True, text=True)
        require("Simulation time limit reached -- at t=0.18s" in result.stdout, name)
        frames = capture(Path(output) / "transport.pcap")
        ids, vectors = {}, {}
        for line in (Path(output) / f"{name}-#0.vec").read_text().splitlines():
            parts = line.split()
            if line.startswith("vector "):
                key = (parts[2].partition('.')[2], parts[3].partition(':')[0])
                ids[parts[1]] = key
                vectors[key] = []
            elif parts and parts[0] in ids:
                vectors[ids[parts[0]]].append((D(parts[2])*10**6, D(parts[3])))

    def app(node, signal):
        return vectors[node + '.app[0]', signal]

    rts = (1280, FORWARD, '101400030300ef00')
    cts = (1562, BACK, '110301ffff00ef00')
    if name == 'TimedTransfer':
        require(frames == [rts, cts, (1852, DATA, '0100010203040506'), (2130, DATA, '020708090a0b0c0d'),
                           (2410, DATA, '030e0f10111213ff'), (2692, BACK, '13140003ff00ef00')], frames)
        require(app('target', 'reassembled') == [(2410, 20)] and
                app('source', 'transferComplete') == [(2692, 20)], name)
        for node, offset, sent, received in [('source', 100, [1282, 1854, 2132, 2412], [1562, 2692]),
                                             ('target', 200, [1564, 2694], [1280, 1852, 2130, 2410])]:
            mac = node + '.can[0].mac'
            require([t for t, _ in vectors[mac, 'canTransmissionConfirmed']] == sent, node)
            for signal, times in [('canTxTimestamp', sent), ('canRxTimestamp', received)]:
                samples = vectors[mac, signal]
                require([t for t, _ in samples] == times, samples)
                require(all(abs(value*10**6 - t - offset) <= D('0.000001') for t, value in samples), samples)
    else:
        require(not app('target', 'reassembled'), name)
        if name != 'BroadcastFailure':
            require(not app('source', 'transferComplete'), name)
        if name == 'Refused':
            require(frames == [rts, (1562, BACK, 'ff02ffffff00ef00')], frames)
            require(app('target', 'transferFailed') == [(1280, 1)], name)
            require(app('source', 'peerAbort') == [(1562, 2)] and app('source', 'transferFailed') == [(1562, 1)], name)
        elif name == 'MissingGrant':
            require(frames == [rts, (11560, FORWARD, 'ff03ffffff00ef00')], frames)
            require(app('source', 'transferFailed') == [(11282, 1)], name)
        elif name == 'SlowSender':
            require(frames[:3] == [rts, cts, (2840, BACK, 'ff03ffffff00ef00')], frames)
            require([i for _, i, _ in frames[3:]] == [DATA] * 3 and
                    all(2840 < t < 5562 for t, _, _ in frames[3:]), frames)
            require(app('target', 'transferFailed') == [(2564, 1)], name)
            require(app('source', 'peerAbort') == [(5562, 3)] and app('source', 'transferFailed') == [(5562, 1)], name)
        elif name == 'BroadcastFailure':
            require(app('target', 'transferFailed') == [(10280, 1)], name)
            require(frames[0][2] == '20140003ff00ef00' and
                    not any(i & 0x03ff0000 == 0xec0000 and p.startswith('ff') for _, i, p in frames), frames)
    print('PASS', name)


if __name__ == '__main__':
    for scenario in ('TimedTransfer', 'Refused', 'MissingGrant', 'SlowSender', 'BroadcastFailure'):
        check(scenario)
