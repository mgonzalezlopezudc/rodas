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
# Seventh-review ID, unique source text, replacement, failing signal or unit check.
CONTROLS = [
    (16, 'signal("firstDifference").filterValue(-2)', 'signal("firstDifference").filterValue(2)', 'firstDifference'),
    (20, 'exactlyTimes(1, on("bus").signal("canAckContributor").within',
     'exactlyTimes(2, on("bus").signal("canAckContributor").within', 'canAckContributor'),
    (26, 'signal("firstDifference").filterValue(20)', 'signal("firstDifference").filterValue(19)', 'firstDifference'),
    (31, 'run == 2 ? 0.8125', 'run == 2 ? 0.75', 'nominalSamplePoint'),
    (34, 'on("bus2").signal("scheduledDetector").filterValue(1)',
     'on("bus2").signal("scheduledDetector").filterValue(0)', 'scheduledDetector'),
    (44, 'SimTime(4973,', 'SimTime(5010,', 'canDeadlineMissed'),
    (51, 'int bit = 31', 'int bit = 32', 'fixedInversions'),
    (57, 'filterValue(12e-6)', 'filterValue(10e-6)', 'dominantInterval'),
    (63, 'c.event.value == *tree', 'c.event.value != *tree', 'canTransmissionConfirmed'),
    (68, 'c.event.value == *tree', 'c.event.value != *tree', 'canTransmissionConfirmed'),
    (70, 'signal("continuingTransmitter").filterValue(0)',
     'signal("continuingTransmitter").filterValue(1)', 'continuingTransmitter'),
    (75, 'signal("driveRequest").filterValue(1)', 'signal("driveRequest").filterValue(0)', 'driveRequest'),
    (101, 'dataBitErrorRate = rate;', 'dataBitErrorRate = 0;', 'berWithinBounds'),
    (108, 'setWireBits(59, 1 - signal->getWireBits(59))', 'setWireBits(59, signal->getWireBits(59))', 'packetReceivedFromLower'),
    (111, '*.badEof.sender.can[0].phy.errorFrameSchedule = "1"',
     '*.badEof.sender.can[0].phy.errorFrameSchedule = ""', 'canTransmissionConfirmed'),
    (124, 'filterValue(5)\n            .filterEvent([](const MatchContext& c) { return c.event.time == SimTime(1,',
     'filterValue(5)\n            .filterEvent([](const MatchContext& c) { return c.event.time == SimTime(2,', 'canProtocolException'),
    (129, 'filterValue(12e-6)', 'filterValue(14e-6)', 'dominantInterval'),
    (154, '15000, 15222, 20462', '15000, 15238, 20462', 'frameStarter'),
    (163, 'SimTime(9036400,', 'SimTime(9036500,', 'canTecChanged'),
    (170, 'signal("ackDecision").filterValue(CAN_ERR_NONE)', 'signal("ackDecision").filterValue(CAN_ERR_ACK)', 'ackDecision'),
    (176, 'packet->isName("clean")', 'packet->isName("corrupt")', 'packetReceivedFromLower'),
    (186, 'xlBits.dataPhaseStart == 18', 'xlBits.dataPhaseStart == 19', 'xlBits.dataPhaseStart == 19'),
    (195, 'req2->setCanId(0x100)', 'req2->setCanId(0x200)', 'compareCanPackets(&p1, &p2) > 0'),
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
    if key in ('can-186', 'can-195'):
        verdict = 'CAN test check failed: ' + expected in result.stdout
    if not result.returncode or not verdict:
        print(f'{key} unexpected outcome, expected {expected}\n{result.stdout}', flush=True)
        return False
    print(f'{key} ({mode}) rejected mutation at {expected}', flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['release'], default='release')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('ids', nargs='*', help='Optional seventh-review IDs such as can-016')
    args = parser.parse_args()
    with (ROOT / 'audit/automotive-seventh-review/assessments.csv').open() as stream:
        files = {r['id']: ROOT / r['file'] for r in csv.DictReader(stream)
                 if r['suite'] == 'can' and r['verdict'] == 'weak'}
    if set(files) != {f'can-{n:03}' for n, *_ in CONTROLS} or set(args.ids) - files.keys():
        parser.error('CAN finding IDs do not match review seven')
    cases = []
    for number, old, new, expected in CONTROLS:
        key = f'can-{number:03}'
        if args.ids and key not in args.ids:
            continue
        path = files[key]
        source = path.read_text()
        if number in (63, 68):
            source = source.replace('#include "../../CanConfirmation.h"', (path.parent / 'CanConfirmation.h').read_text())
        if source.count(old) != 1 or old == new:
            raise ValueError(f'Invalid mutation for {key} in {path}')
        cases.append((key, path, source.replace(old, new), expected, args.mode))
    with ThreadPoolExecutor(max_workers=args.jobs) as executor:
        return int(not all(list(executor.map(run, cases))))


if __name__ == '__main__':
    raise SystemExit(main())
