#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check selection and the observed INET Follow_Up/servo path."""
from decimal import Decimal as D
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def read_vectors(path):
    identifiers, result = {}, {}
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0] == 'vector':
            identifiers[parts[1]] = (parts[2], parts[3])
        elif len(parts) == 4 and parts[0] in identifiers:
            result.setdefault(identifiers[parts[0]], []).append((D(parts[2]), D(parts[3])))
    return result


def main():
    with tempfile.TemporaryDirectory() as output:
        subprocess.run(['rodas', '--release', '-u', 'Cmdenv', '-f', 'selection.ini',
                        '-c', 'Selection', '-r', '0', f'--result-dir={output}'],
                       cwd=HERE, check=True, stdout=subprocess.DEVNULL)
        data = read_vectors(Path(output) / 'Selection-#0.vec')
    root = 'SelectionNetwork.zone.gptp'
    selected = data[(root, 'selectedPort:vector')]
    expected = [(D(t), D(p)) for t, p in [('0', 0), ('.01', 1), ('.3', 2),
                 ('.5', 1), ('.66', 2), ('.9', 0)]]
    if selected != expected:
        raise AssertionError(f'wrong selected-port sequence: {selected}')
    follows = data[(root, 'observedFollowUpPort:vector')]
    expected_ports = [1, 1, 2, 1, 1, 2, 2]
    if [p for _, p in follows] != expected_ports:
        raise AssertionError(f'wrong Follow_Up ports: {follows}')
    servo = data[(root + '.clockServo', 'syncOffset:vector')]
    if [t for t, _ in follows] != [t for t, _ in servo]:
        raise AssertionError('Follow_Up observations and servo updates differ')
    # Run 0 regression in ns. A 100 ppm rate step over 125 ms accounts for
    # 12.5 us of drift. This trace is specific to the selected step servo.
    offsets_ns = [50, 0, -7510, -12500, -12500, -10, 0]
    for i, (time, value) in enumerate(servo):
        expected_time = D('0.12501493') + i * D('0.125')
        if time != expected_time or not value.is_finite() or abs(value * 10**9 - offsets_ns[i]) > D('0.001'):
            raise AssertionError(f'wrong servo sample {i}: {time}, {value}')
    for time, port in follows:
        active = [p for t, p in selected if t <= time][-1]
        if port != active:
            raise AssertionError(f'Follow_Up on nonselected port at {time}')
    print('PASS: injected selection, expiration, tie and selected-port servo updates')


if __name__ == '__main__':
    main()
