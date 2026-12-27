#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise matched scheduler, frame-preemption and scripted-clock scenarios."""
import argparse
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def vectors(path):
    identifiers = {}
    result = defaultdict(list)
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0] == 'vector':
            identifiers[parts[1]] = (parts[2], parts[3])
        elif len(parts) == 4 and parts[0] in identifiers:
            result[identifiers[parts[0]]].append((Decimal(parts[2]), Decimal(parts[3])))
    return result


def samples(data, module, statistic):
    key = (module, statistic + ':vector')
    if key not in data:
        raise AssertionError(f'missing vector {key}')
    return data[key]


def execute(config, ini, debug, output):
    command = ['rodas', '--debug' if debug else '--release', '-u', 'Cmdenv',
               '-f', ini, '-c', config, '-r', '0', f'--result-dir={output}']
    subprocess.run(command, cwd=HERE, check=True, stdout=subprocess.DEVNULL)
    return vectors(Path(output) / f'{config}-#0.vec')


def schedules(debug):
    results, releases = {}, None
    for config in ('Priority', 'Cbs', 'Ats', 'Tas'):
        with tempfile.TemporaryDirectory() as output:
            data = execute(config, 'omnetpp.ini', debug, output)
        current = [samples(data, f'TsnLinearNetwork.client.app[{i}].source', 'packetLengths')
                   for i in range(2)]
        if releases is None:
            releases = current
        elif releases != current:
            raise AssertionError(f'{config}: offered traffic changed')
        expected_camera = [(Decimal('.001') + Decimal('.00008') * i, Decimal(8000))
                           for i in range(176)]
        expected_body = [(Decimal('.001') + Decimal('.001') * i, Decimal(64))
                         for i in range(15)]
        if current != [expected_camera, expected_body]:
            raise AssertionError(f'{config}: unexpected releases')
        summary = []
        for i in range(2):
            ages = samples(data, f'TsnLinearNetwork.server.app[{i}].sink', 'meanBitLifeTimePerPacket')
            expected = {time for time, _ in current[i]}
            seen = set()
            for receive, age in ages:
                created = receive - age
                # The double-valued age vector may differ from picosecond event
                # time by less than a femtosecond.
                match = [time for time in expected if abs(created - time) < Decimal('1e-14')]
                if len(match) != 1 or match[0] in seen or age <= 0:
                    raise AssertionError(f'{config}: unmatched or duplicate flow {i} packet')
                seen.add(match[0])
            if seen != expected:
                raise AssertionError(f'{config}: flow {i} has missing releases: {expected - seen}')
            values = [age for _, age in ages]
            changes = [abs(b - a) for a, b in zip(values, values[1:])]
            summary.append((len(ages), min(values), max(values), sum(values) / len(values),
                            sum(v > Decimal('.0003') for v in values), max(changes, default=Decimal(0))))
        if config == 'Priority':
            root = 'TsnLinearNetwork.switch.eth[1].macLayer.queue.queue'
            camera_in = samples(data, root + '[0]', 'incomingPacketLengths')
            camera_out = samples(data, root + '[0]', 'outgoingPacketLengths')
            body_in = samples(data, root + '[1]', 'incomingPacketLengths')
            body_out = samples(data, root + '[1]', 'outgoingPacketLengths')
            if (camera_in[0] != (Decimal('.001008514'), Decimal(8368)) or
                    camera_out[:2] != [(Decimal('.001008514'), Decimal(8368)),
                                       (Decimal('.001100514'), Decimal(8368))] or
                    body_in[0] != (Decimal('.001009186'), Decimal(512)) or
                    body_out[0] != (Decimal('.001093794'), Decimal(512))):
                raise AssertionError('strict priority did not follow the hand-worked first schedule')
        results[config] = summary
    return results


def pcapng(path):
    data = path.read_bytes()
    position, frames, section, interface = 0, [], False, False
    while position < len(data):
        if position + 12 > len(data):
            raise AssertionError('truncated PCAPNG block')
        kind, length = struct.unpack_from('<II', data, position)
        if length < 12 or length % 4 or position + length > len(data):
            raise AssertionError('invalid PCAPNG block length')
        if struct.unpack_from('<I', data, position + length - 4)[0] != length:
            raise AssertionError('inconsistent PCAPNG block length')
        if kind == 0x0a0d0d0a:
            if data[position + 8:position + 12] != b'\x4d\x3c\x2b\x1a':
                raise AssertionError('expected little-endian PCAPNG')
            section = True
        elif kind == 1:
            if not section or struct.unpack_from('<H', data, position + 8)[0] != 274:
                raise AssertionError('expected IEEE 802.3br mPacket link type')
            interface = True
        elif kind == 6:  # Enhanced Packet Block; writer uses microsecond timestamps.
            interface_id, high, low, captured, wire = struct.unpack_from('<IIIII', data, position + 8)
            if not interface or interface_id != 0:
                raise AssertionError('unexpected capture interface')
            if captured != wire or captured > length - 32:
                raise AssertionError('truncated packet')
            frames.append(((high << 32) + low, data[position + 28:position + 28 + captured]))
        position += length
    return frames


def preemption(debug):
    observations = {}
    for config in ('NoPreemption', 'Preemption'):
        with tempfile.TemporaryDirectory() as output:
            data = execute(config, 'preemption.ini', debug, output)
            cap = Path(output) / f'{config}-#0FramePreemptionShowcase.host1.pcap'
            frames = pcapng(cap)
        releases = [samples(data, f'FramePreemptionShowcase.host1.app[{i}].source', 'packetLengths')
                    for i in range(2)]
        if releases != [[(Decimal('.001'), Decimal(9600))],
                        [(Decimal('.00101'), Decimal(64))]]:
            raise AssertionError(f'{config}: unexpected offered releases')
        delays = []
        for i in range(2):
            age = samples(data, f'FramePreemptionShowcase.host2.app[{i}].sink', 'meanBitLifeTimePerPacket')
            if len(age) != 1:
                raise AssertionError(f'{config}: each receiver must see one application packet')
            received = data[(f'FramePreemptionShowcase.host2.app[{i}].io',
                             'packetReceived:vector(packetBytes)')]
            if received != [(age[0][0], Decimal(1200 if i == 0 else 8))]:
                raise AssertionError(f'{config}: unexpected received packet length')
            delays.append(age[0][1])
        if config == 'NoPreemption':
            if [len(frame) for _, frame in frames] != [1254, 72]:
                raise AssertionError('unexpected unfragmented capture')
        else:
            if [len(frame) for _, frame in frames] != [137, 72, 1129]:
                raise AssertionError('expected first fragment, express frame and final fragment')
            # PHY start marker 0xe6 denotes the first preemptable fragment;
            # the intervening normal frame has SFD 0xd5.
            if (frames[0][1][7] != 0xe6 or frames[1][1][7] != 0xd5 or
                    frames[2][1][6:8] != b'\x61\xe6'):
                raise AssertionError('unexpected physical start markers')
            module = 'FramePreemptionShowcase.host1.eth[0].macLayer.preemptableMacLayer.fragmentFcsInserter'
            fragment_updates = samples(data, module, 'incomingPacketLengths')
            if (Decimal('.00101'), Decimal(1000)) not in fragment_updates:
                raise AssertionError('missing 125-byte fragment at express arrival')
        observations[config] = delays
    if not (observations['Preemption'][1] < observations['NoPreemption'][1] and
            observations['Preemption'][0] > observations['NoPreemption'][0]):
        raise AssertionError('expected earlier express and later camera completion')
    return observations



def failover(debug):
    results = {}
    for config in ('ScriptedFailover', 'LowerDrift', 'LaterFault', 'NoFailover'):
        with tempfile.TemporaryDirectory() as output:
            data = execute(config, 'failover.ini', debug, output)
        root = 'FailoverNetwork.zone.gptp.domain'
        primary = samples(data, root + '[0].clockServo', 'syncOffset')
        backup = samples(data, root + '[1].clockServo', 'syncOffset')
        lost = samples(data, root + '[0].clockServo', 'syncLost')
        times = [Decimal('.00001493') + Decimal('.125') * i for i in range(1, 10)]
        if ([time for time, _ in backup] != times or
                [time for time, _ in primary] != times[:4 if config == 'LaterFault' else 2]):
            raise AssertionError(f'{config}: unexpected synchronization updates')
        expected_loss = Decimal('.87501493') if config == 'LaterFault' else Decimal('.62501493')
        if lost != [(expected_loss, Decimal(1))]:
            raise AssertionError(f'{config}: unexpected primary receipt timeout')
        clock = samples(data, 'FailoverNetwork.zone.clock', 'timeChanged')
        switch = [local - time for time, local in clock if time == Decimal('.81')]
        if not switch:
            raise AssertionError('missing active clock observation at 810 ms')
        if config != 'NoFailover' and (len(switch) < 2 or abs(switch[-1]) > Decimal('1e-9')):
            raise AssertionError(f'{config}: backup did not become active at 810 ms: {switch}')
        if config == 'NoFailover' and len(switch) != 1:
            raise AssertionError('unscripted active-clock switch')
        created = samples(data, 'FailoverNetwork.server.app[0]', 'sampleCreated')
        received = samples(data, 'FailoverNetwork.actuator.app[0]', 'actuated')
        delay = samples(data, 'FailoverNetwork.actuator.app[0]', 'delay')
        late = data.get(('FailoverNetwork.actuator.app[0]', 'late:vector'), [])
        if len(created) != 113 or len(received) != 113 or len(delay) != 113:
            raise AssertionError(f'{config}: missing updates')
        if created != [(Decimal('.025') + Decimal('.01') * i, Decimal(i + 1)) for i in range(113)]:
            raise AssertionError(f'{config}: unexpected release schedule')
        if [value for _, value in created] != [value for _, value in received]:
            raise AssertionError(f'{config}: sample identities do not reconcile')
        for (start, _), (end, _), (when, value) in zip(created, received, delay):
            if when != end or abs((end - start) - value) > Decimal('1e-14'):
                raise AssertionError(f'{config}: actuation delay mismatch')
        expected_late = [(end, identity) for (end, identity), (_, value) in zip(received, delay)
                         if value > Decimal('.00114')]
        if late != expected_late:
            raise AssertionError(f'{config}: deadline misses do not match measured delays')
        results[config] = (switch[0], switch[-1], expected_loss, max(value for _, value in delay), len(late))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    for config, flows in schedules(args.debug).items():
        for name, (count, low, high, mean, missed, jitter) in zip(('camera', 'body'), flows):
            print(f'{config:8} {name:6} received={count:3} age us min/max/mean='
                  f'{low*1000000:.3f}/{high*1000000:.3f}/{mean*1000000:.3f} '
                  f'>300us={missed} max-age-change-us={jitter*1000000:.3f}')
    for config, (camera, body) in preemption(args.debug).items():
        print(f'{config}: camera age {camera*1000000:.3f} us, urgent age {body*1000000:.3f} us')
    for config, (before, after, lost, maximum, misses) in failover(args.debug).items():
        print(f'{config}: 810 ms clock error before/after {before*1000000:.3f}/{after*1000000:.3f} us; '
              f'primary timeout {lost*1000:.3f} ms; max actuation age {maximum*1000000:.3f} us; '
              f'{misses}/113 deadline misses')


if __name__ == '__main__':
    main()
