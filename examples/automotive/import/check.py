#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare a restricted ARXML CAN extract with hand-configured simulation."""
import argparse
import json
import re
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import tempfile

from rodas.automotive.arxml import load
from rodas.automotive.openscenario import load as load_scenario, write_inputs
from rodas.automotive.sumo_scenario import run as run_scenario

HERE = Path(__file__).resolve().parent


def pcap(path):
    data = path.read_bytes()
    if len(data) < 24 or data[:4] != b'\xd4\xc3\xb2\xa1' or struct.unpack_from('<I', data, 20)[0] != 227:
        raise AssertionError('expected microsecond SocketCAN PCAP')
    records, offset = [], 24
    while offset < len(data):
        if offset + 32 > len(data):
            raise AssertionError('truncated CAN capture')
        sec, usec, length, wire = struct.unpack_from('<IIII', data, offset)
        if length != 16 or wire != 16:
            raise AssertionError('expected complete Classical CAN frame')
        canid = struct.unpack_from('>I', data, offset + 16)[0]
        dlc = data[offset + 20]
        if dlc > 8:
            raise AssertionError('invalid CAN length')
        records.append((sec * 1000000 + usec, canid, data[offset + 24:offset + 24 + dlc]))
        offset += 32
    return records


def queue_samples(path, module):
    lines = path.read_text().splitlines()
    matches = [line.split()[1] for line in lines if line.startswith('vector ')
               and line.split()[2:4] == [module, 'incomingPacketLengths:vector']]
    if len(matches) != 1:
        raise AssertionError(f'missing or ambiguous vector {module}')
    return [(Decimal(row[2]), int(row[3])) for line in lines
            if (row := line.split()) and len(row) == 4 and row[0] == matches[0]]


def run(debug, frame=None):
    with tempfile.TemporaryDirectory() as output:
        cmd = ['rodas', '--debug' if debug else '--release', '-u', 'Cmdenv', '-r', '0',
               f'--result-dir={output}']
        if frame is not None:
            if frame.sender != 'Powertrain' or frame.receivers != ('Body',):
                raise AssertionError('ECU map is incomplete')
            params = frame.parameters({'Byte0': 210, 'Byte1': 4, 'Byte2': 254, 'Byte3': 9})
            cmd += [f'--*.powertrainEcu.app[0].{key}={value}' for key, value in params.items()]
            cmd += [f'--*.bus.nominalBitrate={frame.bitrate}bps',
                    f'--*.*Ecu.can[0].bitrate={frame.bitrate}bps']
        subprocess.run(cmd, cwd=HERE, check=True, stdout=subprocess.DEVNULL)
        records = pcap(Path(output) / 'received.pcap')
        releases = queue_samples(Path(output) / 'General-#0.vec',
                                 'CanBusExample.powertrainEcu.can[0].queue')
        return releases, records


def rejection(text, expected):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'bad.arxml'
        path.write_text(text)
        try:
            load(path)
        except ValueError as exc:
            if not re.match(re.escape(str(path)) + r':[1-9]\d*:[1-9]\d*: ', str(exc)) or expected not in str(exc):
                raise AssertionError(f'missing source location or reason: {exc}') from exc
        else:
            raise AssertionError(f'accepted invalid input: {expected}')


NETWORK = HERE.parents[2] / 'showcases/wireless/itsg5/highway/highway.net.xml'
ROUTES = {'ego': ['eb_mid', 'eb_hazard', 'eb_east'],
          'lead': ['eb_mid', 'eb_hazard', 'eb_east']}


def scenario_rejection(text, expected):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'bad.xosc'
        path.write_text(text)
        try:
            load_scenario(path, NETWORK, ROUTES)
        except ValueError as exc:
            if not re.match(re.escape(str(path)) + r':[1-9]\d*:[1-9]\d*: ', str(exc)) or expected not in str(exc):
                raise AssertionError(f'missing source location or reason: {exc}') from exc
        else:
            raise AssertionError(f'accepted invalid scenario: {expected}')


def compare_scenario():
    scenario = load_scenario(HERE / 'encounter.xosc', NETWORK, ROUTES)
    manual = json.loads((HERE / 'manual.actions.json').read_text())
    manual['network'] = str(NETWORK)
    with tempfile.TemporaryDirectory() as output:
        write_inputs(scenario, output)
        saved = json.loads((Path(output) / 'actions.json').read_text())
        imported_events, imported = run_scenario(saved, Path(output) / 'routes.xml')
        manual_events, reference = run_scenario(manual, HERE / 'manual.routes.xml')
    if imported_events != [('Close', 0.7, 'ego'), ('Slow', 1.0, 'ego'), ('Trajectory', 1.5, 'lead'), ('Lane', 2.0, 'ego')] or manual_events != imported_events:
        raise AssertionError(f'unexpected event order: {imported_events}, {manual_events}')
    if len(imported) != 60 or len(reference) != len(imported):
        raise AssertionError('expected two actors sampled for thirty SUMO steps')
    for result, expected in zip(imported, reference):
        if result[:2] != expected[:2] or any(not abs(a - b) <= 1e-6
                                               for a, b in zip(result[2:], expected[2:])):
            raise AssertionError(f'trajectories differ: {result!r} vs {expected!r}')
    response = [(time, speed) for time, actor, x, y, speed in imported
                if actor == 'ego' and time >= 1.0]
    if response[0] != (1.0, 9.0) or response[1] != (1.1, 6.0):
        raise AssertionError(f'unexpected first speed response {response[:2]}')
    first = [(time, speed) for time, actor, x, y, speed in imported
             if actor == 'ego' and 0.7 <= time <= 0.8]
    lateral = [(time, y) for time, actor, x, y, speed in imported
               if actor == 'ego' and 2.0 <= time <= 2.1]
    if first != [(0.7, 10.0), (0.8, 9.0)] or lateral != [(2.0, -11.0), (2.1, -7.5)]:
        raise AssertionError(f'unexpected first speed or lane response: {first}, {lateral}')
    lead = [(time, x, speed) for time, actor, x, y, speed in imported
            if actor == 'lead' and time in (1.5, 1.6, 2.5)]
    expected_lead = [(1.5, 284.75, 8), (1.6, 285.25, 5), (2.5, 289.75, 5)]
    if len(lead) != len(expected_lead) or any(not abs(a - b) <= 1e-6 for row, expected in zip(lead, expected_lead) for a, b in zip(row, expected)):
        raise AssertionError(f'unexpected trajectory samples: {lead}')
    print('SUMO: matched 60 samples; distance trigger 0.7 s, first speed response 0.8 s, lane response 2.1 s, trajectory 1.5–2.5 s')
    text = (HERE / 'encounter.xosc').read_text()
    scenario_rejection(text.replace('SimulationTimeCondition value="1"',
                                    'UnsupportedCondition value="1"'), 'unsupported')
    scenario_rejection(text.replace('<EntityRef entityRef="ego"/>',
                                    '<EntityRef entityRef="missing"/>'), 'unknown actor')
    scenario_rejection(text.replace('<AbsoluteTargetSpeed value="6"/>',
                                    '<AbsoluteTargetSpeed value="6" unit="km/h"/>'), 'unsupported attribute')
    print('Rejected unsupported trigger, broken actor reference and incompatible speed unit with source locations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    frame, = load(HERE / 'vehicle.arxml')
    manual = run(args.debug)
    imported = run(args.debug, frame)
    if imported != manual:
        raise AssertionError(f'import differs from manual: {manual!r} vs {imported!r}')
    releases, received = imported
    if releases != [(Decimal(i) / 1000, 32) for i in range(1, 5)]:
        raise AssertionError(f'unexpected release schedule {releases}')
    if len(received) != 4 or any(identifier != 256 or payload != bytes.fromhex('d204fe09')
                                 for _, identifier, payload in received):
        raise AssertionError(f'unexpected captured frames {received}')
    print(f'CAN: {len(received)} matching frames and release times, first receive {received[0][0]} µs')
    text = (HERE / 'vehicle.arxml').read_text()
    rejection(text.replace('/Vehicle/Powertrain/Connector/Tx', '/Vehicle/Missing/Connector/Tx'), 'unknown qualified reference')
    rejection(text.replace('<VALUE>0.001</VALUE>', '<VALUE unit="ms">1</VALUE>', 1), 'unsupported attribute')
    rejection(text.replace('<START-POSITION>8</START-POSITION>', '<START-POSITION>0</START-POSITION>', 1), 'overlapping')
    rejection(text.replace('</FRAME-PORT-REFS>', '<FRAME-PORT-REF DEST="FRAME-PORT">/Vehicle/Powertrain/Connector/Tx</FRAME-PORT-REF></FRAME-PORT-REFS>'), 'one sender')
    print('Rejected broken reference, incompatible unit attribute, overlapping signals and duplicate sender port with source locations')
    compare_scenario()
