# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check on-bus authenticated freshness updates and brake decisions."""
from pathlib import Path
import struct
import subprocess
import tempfile

from Cryptodome.Cipher import AES
from Cryptodome.Hash import CMAC
from check_autosar27 import AUTO, require
from check_sync29 import vectors, run
from check_autosar28 import controls


def token(counter):
    value = counter.to_bytes(4, 'big')
    mac = CMAC.new(bytes(range(32, 48)), ciphermod=AES)
    mac.update(bytes.fromhex('3210') + value)
    return value + mac.digest()


def capture(path):
    data = path.read_bytes()
    require(data[:4] == b'\xd4\xc3\xb2\xa1' and int.from_bytes(data[20:24], 'little') == 227, path)
    records, pos = [], 24
    while pos < len(data):
        _, _, captured_size, original = struct.unpack_from('<IIII', data, pos)
        ident, length, flags = struct.unpack_from('>IBB', data, pos + 16)
        require(captured_size == original == 72, (captured_size, original))
        records.append((ident, flags, data[pos + 24:pos + 24 + length]))
        pos += 88
    require(pos == len(data), path)
    return records


def distributed(base):
    for config in ('Distributed', 'Missing', 'Revoked'):
        folder = base / config
        values = run(folder, 'management', 'distributed30.ini', config)
        wire = controls(folder / 'can.pcap')
        for node, peer in (('body', 0x601), ('lock', 0x600)):
            observed = values[node + '.app[0]', 'nmCoordinatorReady']
            require(any(ident == peer for _, ident, _ in wire), (config, node, "missing peer traffic"))
            if config == "Distributed":
                require([v for _, v in observed] == [1], (node, observed))
            if config == "Missing":
                require([v for _, v in observed] == ([] if node == "body" else [1]), (node, observed))
                if node == "body":
                    require(any(t > .04 and ident == peer and not payload[1] & 8 for t, ident, payload in wire),
                            (config, "no active lock after scheduled release"))
            changes, previous = [], 0
            for t, ident, payload in wire:
                if ident == peer:
                    ready = int(bool(payload[1] & 8))
                    if ready != previous:
                        changes.append((t, ready))
                        previous = ready
            require(len(observed) == len(changes) and all(
                v == b and abs(t - u) <= 1.01e-6
                for (t, v), (u, b) in zip(observed, changes)), (config, node, observed, changes))
        body = values['body.app[0]', 'nmState']
        lock = values['lock.app[0]', 'nmState']
        require(body[:4] == [(0, 0), (.001, 1), (.021, 2), (.030, 3)], (config, body))
        if config == 'Distributed':
            for node, states in (("body", body), ("lock", lock)):
                ready, = values[node + ".app[0]", "nmCoordinatorReady"]
                require(ready[0] <= states[4][0], (node, ready, states))
            require(body[4:] == [(.04424, 4), (.05424, 0)] and
                    lock == body[:3] + [(.04, 3), (.048, 4), (.058, 0)], (body, lock))
        elif config == 'Missing':
            require(len(body) == 4 and lock == body[:3], (body, lock))
        else:
            require(any(t < .035 and v == 1 for t, v in values['lock.app[0]', 'nmCoordinatorReady']), config)
            require(any(t == .035 and state == 2 for t, state in body) and
                    all(state not in (4, 0) for t, state in lock if t > 0) and
                    (0.035244, 0) in values['lock.app[0]', 'nmCoordinatorReady'], (body, lock))
        print('PASS distributed', config)


def main():
    with tempfile.TemporaryDirectory(prefix='sync30-') as tmp:
        base = Path(tmp)
        distributed(base)
        valid = token(512)
        for name, record, count, manager, brake in (
            ('valid', valid, 1, [0], [0, 0]),
            ('absent', valid, 0, [], [2, 2]),
            ('altered', token(513)[:4] + valid[4:], 1, [2], [2, 2]),
            ('replay', valid, 2, [0, 1], [0, 0]),
        ):
            folder = base / name
            folder.mkdir()
            checkpoint = folder / 'checkpoint'
            cmd = ['rodas', '--release', '-u', 'Cmdenv', '-f', 'sync30.ini', '-r', '0',
                   f'--result-dir={folder}', f'--*.manager.app[0].managerRecord="{record.hex()}"',
                   f'--*.manager.app[0].sendCount={count}',
                   f'--*.receiver.app[0].verifiedFreshnessFile="{checkpoint}"']
            run = subprocess.run(cmd, cwd=AUTO / 'authentication', capture_output=True, text=True)
            require(run.returncode == 0 and 'Simulation time limit reached' in run.stdout,
                    (name, run.stdout[-2000:], run.stderr[-1000:]))
            frames = capture(folder / 'can.pcap')
            records = [p for ident, flags, p in frames if ident == 0x101]
            commands = [p for ident, flags, p in frames if ident == 0x100]
            require(records == [record] * count and len(commands) == 2, (name, frames))
            require([p[8] for p in commands] == [1, 2], (name, commands))
            for i, frame in enumerate(commands, 513):
                mac = CMAC.new(bytes(range(16)), ciphermod=AES)
                mac.update(bytes.fromhex('3210') + frame[:8] + i.to_bytes(4, 'big'))
                require(frame[9:] == mac.digest()[:3], (name, i, frame))
            values = vectors(folder)
            require([v for _, v in values.get(('receiver.app[0]', 'managerResult'), [])] == manager, (name, values))
            require([v for _, v in values.get(('receiver.app[0]', 'brakeResult'), [])] == brake, (name, values))
            require((checkpoint.read_text().strip() if checkpoint.exists() else None) ==
                    ('514' if name in ('valid', 'replay') else None), name)
            print('PASS', name)


if __name__ == '__main__':
    main()
