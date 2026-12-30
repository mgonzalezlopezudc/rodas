#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check selection recovery after an interrupted Sync pair."""
from decimal import Decimal as D
from pathlib import Path
import subprocess
import tempfile
from check_selection import read_vectors

HERE = Path(__file__).resolve().parent
ROOT = 'SelectionNetwork.zone.gptp'


def check(delay):
    with tempfile.TemporaryDirectory() as temp:
        run = subprocess.run(['rodas', '--release', '-u', 'Cmdenv', '-f', 'recovery30.ini',
                              '-c', 'Clock30Recovery', '-r', '0', f'--*.zone.gptp.syncPairTimeout={delay}ms', f'--result-dir={temp}'],
                             cwd=HERE, capture_output=True, text=True)
        assert run.returncode == 0 and '<!> Error:' not in run.stdout and '\nEnd.' in run.stdout, run.stdout[-3000:] + run.stderr
        data = read_vectors(Path(temp) / 'Clock30Recovery-#0.vec')
        selected = data[(ROOT, 'selectedPort:vector')]
        deferred = data[(ROOT, 'selectionDeferred:vector')]
        follows = data[(ROOT, 'observedFollowUpPort:vector')]
        servo = data[(ROOT + '.clockServo', 'syncOffset:vector')]
        assert deferred == [(D('.125010'), D(2))], deferred
        assert [p for _, p in selected] == [0, 1, 2], selected
        deadline = D('.125') + D(delay) / 1000
        assert deadline < selected[-1][0] < deadline + D('.000010'), selected
        assert not any(p == 1 for _, p in follows), follows
        assert any(p == 2 and t > selected[-1][0] for t, p in follows), follows
        assert [t for t, _ in follows] == [t for t, _ in servo]
        print('PASS: missing Follow_Up, deferred selection and later servo update', selected, follows)


        return selected[-1][0]


def main():
    early = check(2)
    late = check(4)
    assert late - early == D('.002'), (early, late)


if __name__ == '__main__':
    main()
