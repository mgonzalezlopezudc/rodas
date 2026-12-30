#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check the bounded Announce hop limit and selected-link peer delay."""
from decimal import Decimal as D
from pathlib import Path
import subprocess
import tempfile

from check_selection import read_vectors
from check_announce import frames

HERE = Path(__file__).resolve().parent
ROOT = 'SelectionNetwork.zone.gptp'


def main():
    with tempfile.TemporaryDirectory() as temp:
        jobs = []
        for case in ('Clock29Steps254', 'Clock29Steps255', 'Clock29Path', 'Clock29Loop', 'Clock29Failover'):
            out = Path(temp) / case
            out.mkdir()
            log = (out / 'run.log').open('w')
            job = subprocess.Popen(['rodas', '--release', '-u', 'Cmdenv', '-f', 'clock29.ini',
                                    '-c', case, '-r', '0', f'--result-dir={out}'],
                                   cwd=HERE, stdout=log, stderr=subprocess.STDOUT)
            jobs.append((case, out, log, job))
        for case, out, log, job in jobs:
            code = job.wait()
            log.close()
            text = (out / 'run.log').read_text()
            assert code == 0 and '<!> Error:' not in text and '\nEnd.' in text, text[-3000:]
            vectors = read_vectors(out / f'{case}-#0.vec')
            selected = vectors[(ROOT, 'selectedPort:vector')]
            expected = [0, 1, 2, 1] if case == 'Clock29Failover' else ([0, 1] if case.endswith('255') or case.endswith('Loop') else [0, 1, 2])
            assert [v for _, v in selected] == expected, selected
            captures = {port: [f[14:] for f in frames(out / f'port{port}.pcap')
                               if f[12:14] == bytes.fromhex("88f7")] for port in (1, 2)}
            if case in ('Clock29Path', 'Clock29Loop'):
                # The receiver emits Pdelay_Req with its own source clock identity.
                identities = {p[20:28] for packets in captures.values() for p in packets if p[0] & 15 == 2}
                assert len(identities) == 1, identities
                receiver, = identities
                assert len(receiver) == 8 and int.from_bytes(receiver, 'big') > 2
                received = vectors[(ROOT, 'receivedAnnouncePort:vector')]
                for time, port in selected[1:]:
                    assert [t for t, v in received if v == port and t <= time] == [D('.01000821'), time]
                    assert time == D('.11000821')
            for port, packets in captures.items():
                announces = [p for p in packets if p[0] & 15 == 11]
                assert len(announces) >= 2, (case, port)
                for ptp in announces:
                    assert int.from_bytes(ptp[20:28], 'big') == port
                    steps = int(case[-3:]) if port == 2 and 'Steps' in case else 0
                    assert int.from_bytes(ptp[61:63], 'big') == steps
                    if case in ('Clock29Path', 'Clock29Loop'):
                        assert int.from_bytes(ptp[2:4], 'big') == 76
                        assert ptp[64:68] == bytes([0, 8, 0, 8])
                        expected_id = receiver if case == 'Clock29Loop' and port == 2 else port.to_bytes(8, 'big')
                        assert ptp[68:76] == expected_id
            delay = vectors[(ROOT, 'pdelay:vector')]
            assert len(delay) >= 2 and all(v > 0 for _, v in delay), delay
            clock = vectors[('SelectionNetwork.zone.clock', 'timeChanged:vector')]
            errors = [abs(value - time) for time, value in clock if D('.25') <= time <= D('.35')]
            assert errors and max(errors) < D('0.000006'), max(errors)
            if case == 'Clock29Failover':
                assert any(t > D('.46') and t < D('.81') for t, _ in delay)
                assert any(t > D('.81') for t, _ in delay)
            print(case, 'selected:', selected, 'peer delay:', delay, 'max clock error:', max(errors))


if __name__ == '__main__':
    main()
