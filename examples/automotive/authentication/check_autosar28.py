# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise multi-peer CAN sleep gating and receiver freshness checkpoints."""
from pathlib import Path
import struct
import subprocess
import tempfile

from check_autosar27 import AUTO, Run, captured, require


def controls(path):
    data = path.read_bytes()
    require(data[:4] == bytes.fromhex('d4c3b2a1') and int.from_bytes(data[20:24], 'little') == 227, path)
    frames, pos = [], 24
    while pos < len(data):
        sec, us, size, original = struct.unpack_from('<IIII', data, pos)
        frame = data[pos + 16:pos + 16 + size]
        require(size == original == len(frame) and size >= 8 + frame[4], pos)
        frames.append((sec + us / 1e6, int.from_bytes(frame[:4], 'big'), bytes(frame[8:8 + frame[4]])))
        pos += 16 + size
    require(pos == len(data), path)
    return frames


def receiver_run(base, name, checkpoint, initial=0, fault=None, error=None):
    folder = base / name
    folder.mkdir()
    command = ['rodas', '--release', '-u', 'Cmdenv', '-f', 'omnetpp.ini', '-c', 'Authentic', '-r', '0',
               f'--result-dir={folder}', '--*.secure=true',
               f'--*.sink.verifiedFreshnessFile="{checkpoint}"',
               f'--*.source.app[0].initialFreshness={initial}']
    if fault:
        command += [f'--*.source.app[0].simulationFault="{fault}"', '--*.source.app[0].faultSerial=9']
    result = subprocess.run(command, cwd=AUTO / 'authentication', capture_output=True, text=True)
    require((result.returncode == 0) == (error is None), (name, result.stdout, result.stderr))
    if error:
        require(error in result.stdout + result.stderr, name)
        return
    values, ids = {}, {}
    vec, = folder.glob('*.vec')
    for line in vec.read_text().splitlines():
        parts = line.split()
        if line.startswith('vector '):
            ids[parts[1]] = (parts[2].partition('.')[2], parts[3].split(':')[0])
            values[ids[parts[1]]] = []
        elif parts and parts[0].isdigit():
            values[ids[parts[0]]].append(float(parts[3]))
    return captured(folder / 'can.pcap'), values


def main():
    with tempfile.TemporaryDirectory(prefix='autosar28-') as temp:
        base = Path(temp)
        for config in ('CoordinatorGroup', 'CoordinatorGroupMissing', 'CoordinatorGroupRevoked'):
            run = Run(base, AUTO / 'management', config)
            wire = controls(base / run.name / 'management.pcap')
            state = run.samples['lock.app[0]', 'nmState']
            ready = run.samples['lock.app[0]', 'nmCoordinatorReady']
            print(config, state, ready)
            # Observe the advertised bits even in negative cases. A silent
            # second sender cannot distinguish revocation from missing readiness.
            peers = [(t, i, bool(p[1] & 8)) for t, i, p in wire if i in (0x600, 0x602)]
            require(any(i == 0x600 and bit and .035 <= t < .037 for t, i, bit in peers), peers)
            require(any(i == 0x602 for _, i, _ in peers), peers)
            second = [t for t, i, bit in peers if i == 0x602 and bit]
            if config == 'CoordinatorGroupMissing':
                require(not second, peers)
            else:
                require(second and .050 <= second[0] < .052, peers)
            if config == 'CoordinatorGroupRevoked':
                require(any(i == 0x600 and not bit and .040 <= t < .042 for t, i, bit in peers), peers)
            expected = [(0, 0), (.001244, 1), (.021244, 3)]
            if config == 'CoordinatorGroup':
                require(ready == [(.050238, 1)] and abs(second[0] - ready[0][0]) <= 1e-6, ready)
                expected += [(.075238, 4), (.085238, 0)]
            else:
                require(not ready, ready)
            require(state == expected, (config, state))
        checkpoint = base / 'receiver.txt'
        frames, values = receiver_run(base, 'first', checkpoint)
        require([p[8] for p in frames] == list(range(1, 10)), 'first wire')
        require(values['sink', 'authenticationResult'] == [0] * 9 and checkpoint.read_text().strip() == '9', 'first receiver')
        frames, values = receiver_run(base, 'replay', checkpoint)
        require([p[8] for p in frames] == list(range(1, 10)), 'replay wire')
        require(values['sink', 'authenticationResult'] == [1] * 9 and checkpoint.read_text().strip() == '9', 'replay receiver')
        frames, values = receiver_run(base, 'advance', checkpoint, initial=9)
        require([p[8] for p in frames] == list(range(10, 19)), 'advance wire')
        require(values['sink', 'authenticationResult'] == [0] * 9 and checkpoint.read_text().strip() == '18', 'advance receiver')
        rejected = base / 'rejected.txt'
        frames, values = receiver_run(base, 'bad-tag', rejected, fault='badTag')
        require([p[8] for p in frames] == list(range(1, 10)), 'bad tag wire')
        require(values['sink', 'authenticationResult'] == [0] * 8 + [2] and
                rejected.read_text().strip() == '8', 'bad tag advanced checkpoint')
        bad = base / 'invalid.txt'
        bad.write_text('-1\n')
        receiver_run(base, 'invalid', bad, error='Invalid freshness reservation file')
        require(bad.read_text() == '-1\n', 'invalid checkpoint changed')
        receiver_run(base, 'unwritable', base / 'missing' / 'checkpoint', error='Cannot write freshness reservation')
        print('Receiver checkpoint: 1–9 accepted, replay rejected, 10–18 accepted; invalid/unwritable files fail')


if __name__ == '__main__':
    main()
