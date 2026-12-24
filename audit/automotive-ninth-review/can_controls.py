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
# Eighth-review ID, unique source text, replacement, expected failing signal.
CONTROLS = [
    (16, 'SimTime(8026,', 'SimTime(8022,', 'canArbitrationLost'),
    (26, 'SimTime(5042, SIMTIME_US) && c.event.packet', 'SimTime(5040, SIMTIME_US) && c.event.packet', 'canFrameDropped'),
    (34, 'on("ecuD.can[0].mac").signal("canRecChanged").filterValue(1)',
     'on("ecuD.can[0].mac").signal("canRecChanged").filterValue(2)', 'canRecChanged'),
    (57, 'signal("submittedFdf").filterValue(1)', 'signal("submittedFdf").filterValue(0)', 'submittedFdf'),
    (65, 'emit(registerSignal("observedActiveFlag"),',
     '''if (simTime() == SimTime(5232, SIMTIME_US))
                    getParentModule()->getSubmodule("mac")->emit(registerSignal("canTransmissionConfirmed"), 123L);
                emit(registerSignal("observedActiveFlag"),''', 'canTransmissionConfirmed'),
    (69, 'signal("reactionB").filterValue(34500e-9)', 'signal("reactionB").filterValue(-1)', 'reactionB'),
    (71, 'emit(registerSignal("detectedBitError"),',
     '''if (simTime() == SimTime(7036500, SIMTIME_NS))
                    getParentModule()->getSubmodule("mac")->emit(registerSignal("canTransmissionConfirmed"), 123L);
                emit(registerSignal("detectedBitError"),''', 'canTransmissionConfirmed'),
    (93, 'never(on("badCrc.bus").signal("canAckPulseScheduled")',
     'never(on("clean.bus").signal("canAckPulseScheduled")', 'canAckPulseScheduled'),
    (95, 'on("lateAck.sender.can[0].mac").signal("canTxAborted")\n            .filterEvent(atNs(1202000))',
     'on("lateAck.sender.can[0].mac").signal("canTxAborted")\n            .filterEvent(atNs(1204000))', 'canTxAborted'),
    (108, 'on("badPcrc.receiver.can[0].mac").signal("canRecChanged").filterValue(1)',
     'on("badPcrc.receiver.can[0].mac").signal("canRecChanged").filterValue(2)', 'canRecChanged'),
    (111, '*.earlyEof.sender.can[0].phy.injectedErrorType = "eofPenultimate"',
     '*.earlyEof.sender.can[0].phy.injectedErrorType = "eof"', 'packetReceivedFromLower'),
    (119, 'signal("canRecChanged").filterValue(1)', 'signal("canRecChanged").filterValue(2)', 'canRecChanged'),
    (122, 'attempt == 1 ? "corrupt" : "clean"', 'attempt == 1 ? "clean" : "corrupt"', 'packetReceivedFromLower'),
    (129, 'errorTime + SimTime(28,', 'errorTime + SimTime(26,', 'canBusErrorTime'),
    (163, 'wire.bits[21] = 0;', 'wire.bits[22] = 0;', 'laterReaction'),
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
    if not result.returncode or not verdict:
        print(f'{key} unexpected outcome, expected {expected}\n{result.stdout}', flush=True)
        return False
    print(f'{key} ({mode}) rejected mutation at {expected}', flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['release'], default='release')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('ids', nargs='*', help='Optional eighth-review IDs such as can-016')
    args = parser.parse_args()
    with (ROOT / 'audit/automotive-eighth-review/assessments.csv').open() as stream:
        files = {r['id']: ROOT / r['file'] for r in csv.DictReader(stream)
                 if r['suite'] == 'can' and r['verdict'] == 'weak'}
    if set(files) != {f'can-{n:03}' for n, *_ in CONTROLS} or set(args.ids) - files.keys():
        parser.error('CAN finding IDs do not match review eight')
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
