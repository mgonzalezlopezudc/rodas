#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise received Announce priority, expiration, recovery, and capture bytes."""
import struct
import subprocess
import tempfile
from decimal import Decimal as D
from pathlib import Path
from check_selection import read_vectors

HERE = Path(__file__).resolve().parent


def frames(path):
    data = path.read_bytes()
    if data[:4] != b'\xd4\xc3\xb2\xa1':
        raise AssertionError(f'not a little-endian microsecond PCAP: {path}')
    offset = 24
    result = []
    while offset < len(data):
        _, _, captured, original = struct.unpack_from('<IIII', data, offset)
        offset += 16
        assert captured == original and offset + captured <= len(data)
        result.append(data[offset:offset + captured])
        offset += captured
    assert offset == len(data)
    return result


def main():
    cases = ['Announce', 'AnnounceReverse', 'AnnounceWrongDomain']
    with tempfile.TemporaryDirectory() as temp:
        jobs = []
        for case in cases:
            out = Path(temp) / case
            out.mkdir()
            log = (out / 'run.log').open('w')
            job = subprocess.Popen(['rodas', '--release', '-u', 'Cmdenv', '-f', 'announce.ini',
                                    '-c', case, '-r', '0', f'--result-dir={out}'],
                                   cwd=HERE, stdout=log, stderr=subprocess.STDOUT)
            jobs.append((case, out, log, job))
        for case, out, log, job in jobs:
            code = job.wait()
            log.close()
            output = (out / 'run.log').read_text()
            if code or '<!> Error:' in output or '\nEnd.' not in output:
                raise AssertionError(f'{case} failed: {output[-3000:]}')
            data = read_vectors(out / f'{case}-#0.vec')
            root = 'SelectionNetwork.zone.gptp'
            selected = data[(root, 'selectedPort:vector')]
            expected = {
                'Announce': [('0', 0), ('.01000725', 1), ('.46000725', 2), ('.81000725', 1)],
                'AnnounceReverse': [('0', 0), ('.01000725', 1), ('.01000725', 2)],
                'AnnounceWrongDomain': [('0', 0), ('.01000725', 1), ('.46000725', 0), ('.81000725', 1)],
            }[case]
            assert selected == [(D(t), D(p)) for t, p in expected], (case, selected)
            received = data[(root, 'receivedAnnouncePort:vector')]
            assert any(p == 1 for _, p in received)
            assert any(p == 2 for _, p in received) == (case != 'AnnounceWrongDomain')
            follows = data[(root, 'observedFollowUpPort:vector')]
            servo = data[(root + '.clockServo', 'syncOffset:vector')]
            assert [t for t, _ in follows] == [t for t, _ in servo]
            assert all(p == [v for t, v in selected if t <= time][-1] for time, p in follows)
            if case == 'Announce':
                assert [p for _, p in follows] == [1, 1, 2, 2, 2, 1, 1, 1]
            # The recorder serializes the Ethernet frame observed at each NIC.
            # Inspect the fixed PTP header and Announce body at their byte offsets.
            for port, priority, identity in [(1, 100, 1), (2, 90 if case == 'AnnounceReverse' else 110, 2)]:
                captured = frames(out / f'port{port}.pcap')
                assert captured, (case, port)
                domain = 1 if port == 2 and case == 'AnnounceWrongDomain' else 0
                for frame in captured:
                    assert frame[:6] == bytes.fromhex('0180c200000e') and frame[12:14] == b'\x88\xf7'
                    ptp = frame[14:78]
                    assert len(ptp) == 64 and ptp[0] & 15 == 11 and ptp[1] & 15 == 2
                    assert int.from_bytes(ptp[2:4], 'big') == 64 and ptp[4] == domain
                    assert int.from_bytes(ptp[20:28], 'big') == identity
                    assert int.from_bytes(ptp[28:30], 'big') == 1
                    assert ptp[47:53] == bytes([priority, 248, 254, 255, 255, 128])
                    assert int.from_bytes(ptp[53:61], 'big') == identity
                    assert int.from_bytes(ptp[61:63], 'big') == 0
    print('PASS: captured Announce fields, priority selection, timeout, recovery, and domain filtering')


if __name__ == '__main__':
    main()
