#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check ordered Path Trace entries and selected-port delay attribution."""
from decimal import Decimal as D
from pathlib import Path
import subprocess
import tempfile

from check_announce import frames
from check_selection import read_vectors

HERE = Path(__file__).resolve().parent
ROOT = 'SelectionNetwork.zone.gptp'


def main():
    with tempfile.TemporaryDirectory() as temp:
        for case in ('Clock30Path', 'Clock30Loop', 'Clock30Failover', 'Clock30Deferred'):
            out = Path(temp) / case
            out.mkdir()
            run = subprocess.run(['rodas', '--release', '-u', 'Cmdenv', '-f', 'clock30.ini',
                                  '-c', case, '-r', '0', f'--result-dir={out}'],
                                 cwd=HERE, capture_output=True, text=True)
            assert run.returncode == 0 and '<!> Error:' not in run.stdout and '\nEnd.' in run.stdout, run.stdout[-3000:] + run.stderr
            vectors = read_vectors(out / f'{case}-#0.vec')
            selected = vectors[(ROOT, 'selectedPort:vector')]
            expected = {'Clock30Path': [0, 1, 2], 'Clock30Loop': [0, 1],
                        'Clock30Failover': [0, 1, 2, 1], 'Clock30Deferred': [0, 1, 2]}[case]
            assert [v for _, v in selected] == expected, selected
            if case == 'Clock30Deferred':
                deferred = vectors[(ROOT, 'selectionDeferred:vector')]
                follows = vectors[(ROOT, 'observedFollowUpPort:vector')]
                servo = vectors[(ROOT + '.clockServo', 'syncOffset:vector')]
                assert deferred == [(D('.125010'), D(2))], deferred
                assert selected[-1][0] > deferred[0][0], selected
                assert (selected[-1][0], D(1)) in follows, follows
                assert any(t > selected[-1][0] and p == 2 for t, p in follows), follows
                assert [t for t, _ in follows] == [t for t, _ in servo]
                print(case, 'deferred', deferred, 'selection', selected, 'follow-ups', follows)
                continue
            delay = vectors[(ROOT, 'pdelay:vector')]
            ports = vectors[(ROOT, 'peerDelayPort:vector')]
            assert len(delay) >= 2 and [t for t, _ in delay] == [t for t, _ in ports], (delay, ports)
            assert all(value > 0 for _, value in delay), delay
            assert all(port == [v for t, v in selected if t <= time][-1] for time, port in ports), ports
            follows = vectors[(ROOT, 'observedFollowUpPort:vector')]
            servo = vectors[(ROOT + '.clockServo', 'syncOffset:vector')]
            assert [t for t, _ in follows] == [t for t, _ in servo]
            assert all(port == [v for t, v in selected if t <= time][-1] for time, port in follows)
            if case == 'Clock30Failover':
                assert {1, 2} <= {p for _, p in ports} and {1, 2} <= {p for _, p in follows}
                assert any(t > D('.81') and p == 1 for t, p in ports), ports
                assert any(t > D('.81') and p == 1 for t, p in follows), follows
            else:
                captures = {p: [f[14:] for f in frames(out / f'port{p}.pcap')
                                 if f[12:14] == bytes.fromhex('88f7')] for p in (1, 2)}
                receiver_ids = {f[20:28] for packets in captures.values() for f in packets if f[0] & 15 == 2}
                assert len(receiver_ids) == 1, receiver_ids
                receiver, = receiver_ids
                for port in (1, 2):
                    announces = [f for f in captures[port] if f[0] & 15 == 11]
                    assert len(announces) >= 2
                    expected_ids = ([1, 3, 4] if port == 1 else [2, 5, 6])
                    expected_bytes = b''.join(i.to_bytes(8, 'big') for i in expected_ids)
                    if case == 'Clock30Loop' and port == 2:
                        expected_bytes += receiver
                    for frame in announces:
                        length = len(expected_bytes)
                        assert int.from_bytes(frame[61:63], 'big') == len(expected_bytes) // 8 - 1
                        assert int.from_bytes(frame[2:4], 'big') == 68 + length
                        assert frame[64:68] == b'\x00\x08' + length.to_bytes(2, 'big')
                        assert frame[68:68 + length] == expected_bytes
            print(case, 'selection', selected, 'delay ports', ports, 'follow-ups', follows)
    print('PASS: ordered path identities, loop rejection, delay attribution and failover observations')


if __name__ == '__main__':
    main()
