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
# Sixth-review ID, unique source text, replacement, failing signal.
CONTROLS = [
    (16, 'SimTime(6004,', 'SimTime(6006,', 'canArbitrationLost'),
    (18, 'never(on("bus").signal("canAckContributor")', 'never(on("ecuA.can[0].phy").signal("observedTxError")', 'observedTxError'),
    (22, 'c.event.value == treeB &&', 'c.event.value == treeA &&', 'canTransmissionConfirmed'),
    (26, 'first ? 5070 : 10062', 'first ? 5072 : 10062', 'canBusErrorTime'),
    (27, 'exactlyTimes(2, on("ecuB.can[0].mac").signal("canTecChanged")',
     'exactlyTimes(1, on("ecuB.can[0].mac").signal("canTecChanged")', 'canTecChanged'),
    (31, 'case 17: return t == SimTime(35500', 'case 17: return t == SimTime(36000', 'canReceiverSampleTime'),
    (34, 'ecuD.can[0].phy").signal("observedDetectorErrorType").filterValue(CAN_ERR_FORM)',
     'ecuD.can[0].phy").signal("observedDetectorErrorType").filterValue(-CAN_ERR_FORM)', 'observedDetectorErrorType'),
    (44, 'SimTime(c.event.value) == received - created', 'SimTime(c.event.value) == received - released', 'canDeadlineMissed'),
    (57, 'SimTime(c.event.value) == SimTime(28,', 'SimTime(c.event.value) == SimTime(26,', 'canBusErrorTime'),
    (64, 'filterValue(3).filterEvent(at(4086000))', 'filterValue(2).filterEvent(at(4086000))', 'canAckSample'),
    (74, 'c.event.value == goodTree', 'c.event.value != goodTree', 'canTransmissionConfirmed'),
    (75, 'fdExceptionEntry + xlAckOffset + SimTime(34,', 'fdExceptionEntry + xlAckOffset + SimTime(22,', 'canProtocolException'),
    (78, '25312 + (group - 4) * 22', '25000 + group * 22', 'observedIdleGroup'),
    (79, 'xlAckOffset + SimTime(22,', 'xlAckOffset + SimTime(20,', 'canProtocolException'),
    (83, 'SimTime(73971105,', 'SimTime(74000000,', 'canReceiverSampleTime'),
    (86, 'filterValue(CAN_BUS_OFF).within(0.05)', 'filterValue(CAN_ERROR_PASSIVE).within(0.05)', 'canErrorStateChanged'),
    (90, 'validation + SimTime(2,', 'validation + SimTime(0,', 'canTransmissionConfirmed'),
    (93, 'signal->setWireBits(98, 1)', 'signal->setWireBits(98, 0)', 'badCrc.receiver.can[0].mac signal=packetReceivedFromLower'),
    (95, 'lateAck.bus.nodePositions = "0, 151"', 'lateAck.bus.nodePositions = "0, 149"', 'canAckSample'),
    (100, '!shortFrames.erase(c.event.treeId)', '!shortFrames.erase(-1)', 'packetReceivedFromLower'),
    (101, 'ecuF.app[1].sendCount = 1', 'ecuF.app[1].sendCount = 0', 'packetReceivedFromLower'),
    (104, 'cleanDeliveries.insert(c.event.treeId)', 'cleanDeliveries.insert(0)', 'packetReceivedFromLower'),
    (106, "expected[21] = '1'", "expected[22] = '1'", 'Unexpected SDT wire bit 21'),
    (108, 'atNs(410000000)', 'atNs(410000100)', 'canWireValidationError'),
    (111, 'atNs(430103400)', 'atNs(430101400)', 'canBusOverloadTime'),
    (113, 'getByte(0) == 0xaa', 'getByte(0) == 0xab', 'packetSentToLower'),
    (129, 'filterValue(-CAN_ERR_STUFF)', 'filterValue(CAN_ERR_STUFF)', 'observedDetectorErrorType'),
    (138, 'SimTime(15436,', 'SimTime(15438,', 'packetReceivedFromLower'),
    (150, 'SimTime(8608,', 'SimTime(9108,', 'canErrorStateChanged'),
    (152, '20216 + 238 * i', '20214 + 238 * i', 'canTransmissionConfirmed'),
    (154, 'signal("bidState").filterValue(CAN_ERROR_PASSIVE)', 'signal("bidState").filterValue(CAN_ERROR_ACTIVE)', 'bidState'),
    (157, 'signal("bidState").filterValue(CAN_ERROR_ACTIVE)', 'signal("bidState").filterValue(CAN_ERROR_PASSIVE)', 'bidState'),
    (158, 'err->setDominantAfterErrorFlag(dominant)', 'err->setDominantAfterErrorFlag(false)', 'canRecChanged'),
    (160, 'err->setDuringArbitration(arbitration)', 'err->setDuringArbitration(false)', 'canTecChanged'),
    (163, 'SimTime(312500,', 'SimTime(262500,', 'canTxSampleOffset'),
    (166, 'return selectedBit >= 18 &&', 'return selectedBit >= 214 &&', 'canInjectedErrorBitPos'),
    (167, '3100500 + i * 1000000', '3100500 + i * 1100000', 'canTransmissionConfirmed'),
    (169, 'SimTime(63100000,', 'SimTime(61100000,', 'canReceiverSampleTime'),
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
    if key in ('can-093', 'can-106'):
        verdict = expected in result.stdout
    if not result.returncode or not verdict:
        print(f'{key} unexpected outcome, expected {expected}\n{result.stdout}', flush=True)
        return False
    print(f'{key} ({mode}) rejected mutation at {expected}', flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['release', 'debug'], default='release')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('ids', nargs='*', help='Optional sixth-review IDs such as can-016')
    args = parser.parse_args()
    with (ROOT / 'audit/automotive-sixth-review/assessments.csv').open() as stream:
        files = {r['id']: ROOT / r['file'] for r in csv.DictReader(stream)
                 if r['suite'] == 'can' and r['verdict'] in ('weak', 'faulty-regression')}
    if set(files) != {f'can-{n:03}' for n, *_ in CONTROLS} or set(args.ids) - files.keys():
        parser.error('CAN finding IDs do not match review six')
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
