#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the CAN negative controls in temporary sibling fixtures.

Each change either alters the stimulus or asks for a deliberately incorrect
observation. A compiler failure, timeout or unrelated signal cannot pass.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import os
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]
# Ninth-review ID, unique source text, replacement, expected failure.
# Keep the same bus timing and indications while removing controller checks.
CONTROLS = [
    (16, '*.bus.enableControllerMonitoring = true', '*.bus.enableControllerMonitoring = false', 'canArbitrationSample'),
    (26, '*.bus.enableControllerMonitoring = true', '*.bus.enableControllerMonitoring = false', 'canCollisionSample'),
    (34, 'signal("canExcessPropagationTime").filterValue(375e-9)',
     'signal("canExcessPropagationTime").filterValue(625e-9)', 'canExcessPropagationTime'),
    # Exchange two bid classifications without changing any total.
    (101, 'auto allBids = clean;', """if (index == 4 && !clean.empty() && !corrupt.empty()) {
            auto a = clean.extract(clean.begin());
            auto b = corrupt.extract(corrupt.begin());
            corrupt.insert(std::move(a));
            clean.insert(std::move(b));
        }
        auto allBids = clean;""", 'BER trial bid and delivery trees disagree'),
    (108, '*.*Pcrc.bus.enableControllerMonitoring = true', '*.*Pcrc.bus.enableControllerMonitoring = false', 'canPcrcMismatch'),
    (129, '*.slipped.bus.enableControllerMonitoring = true', '*.slipped.bus.enableControllerMonitoring = false', 'canActiveFlagDrive'),
    (163, 'SimTime(9036375000, SIMTIME_PS)', 'SimTime(9036475000, SIMTIME_PS)', 'canSecondarySample'),
]


def run(case):
    key, path, source, expected, mode = case
    with tempfile.NamedTemporaryFile(mode='w', prefix='CanControl', suffix='.test', dir=path.parent) as tmp:
        # A PASS from the unaffected iteration can satisfy %contains.
        # Have opp_test surface the other iteration's exact failure reason.
        if '%extraargs: -r' in source and '%not-contains: stdout' not in source:
            verdict = re.search(r'^PROTOCOLTEST .*: PASS$', source, re.M).group()
            source += '\n%not-contains: stdout\n' + verdict.replace(': PASS', ': FAIL') + '\n'
        tmp.write(source)
        tmp.flush()
        result = subprocess.run([ROOT / 'tests/run-test', tmp.name], cwd=ROOT, text=True,
                                env=dict(os.environ, MODE=mode), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=600)
    verdict = re.search(r'^PROTOCOLTEST .*: FAIL\n\s*reason: .*signal=' + re.escape(expected) + r'\b', result.stdout, re.M)
    if key == 'can-101':
        verdict = re.search(r'Error: .*' + re.escape(expected), result.stdout)
    if not result.returncode or not verdict:
        print(f'{key} unexpected outcome, expected {expected}\n{result.stdout}', flush=True)
        return False
    print(f'{key} ({mode}) rejected mutation at {expected}', flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['release'], default='release')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('ids', nargs='*', help='Optional ninth-review IDs such as can-016')
    args = parser.parse_args()
    with (ROOT / 'audit/automotive-ninth-review/assessments.csv').open() as stream:
        files = {r['id']: ROOT / r['file'] for r in csv.DictReader(stream)
                 if r['suite'] == 'can' and r['verdict'] == 'weak'}
    if set(files) != {f'can-{n:03}' for n, *_ in CONTROLS} or set(args.ids) - files.keys():
        parser.error('CAN finding IDs do not match review nine')
    cases = []
    for number, old, new, expected in CONTROLS:
        key = f'can-{number:03}'
        if args.ids and key not in args.ids:
            continue
        path = files[key]
        source = path.read_text()
        if source.count(old) != 1 or old == new:
            raise ValueError(f'Invalid mutation for {key} in {path}')
        cases.append((key, path, source.replace(old, new), expected, args.mode))
    with ThreadPoolExecutor(max_workers=args.jobs) as executor:
        return int(not all(list(executor.map(run, cases))))


if __name__ == '__main__':
    raise SystemExit(main())
