#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare simultaneous eight-byte updates on CAN FD and 10BASE-T1S."""
import argparse
from collections import Counter
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
RELEASES = [Decimal(i) / 1000 for i in range(1, 11)]
SIGNAL = b'\xaa' * 8
DEADLINE = Decimal('0.0003')


def samples(path, module, statistic):
    lines = path.read_text().splitlines()
    identifiers = [line.split()[1] for line in lines if line.startswith('vector ')
                   and line.split()[2:4] == [module, statistic]]
    if len(identifiers) != 1:
        raise AssertionError(f'missing or ambiguous vector {module} {statistic}')
    return [(Decimal(parts[2]), int(parts[3])) for line in lines
            if (parts := line.split()) and parts[0] == identifiers[0] and len(parts) == 4]


def opportunity_counts(path, count):
    """Join coordinator opportunity-end samples with the next ID, by event."""
    lines = path.read_text().splitlines()
    module = "MultidropNetwork.controller.eth[0].plca"
    ids = {}
    for name in ("curID:vector", "numPacketsPerTo:vector"):
        matches = [line.split()[1] for line in lines if line.startswith("vector ")
                   and line.split()[2:4] == [module, name]]
        if len(matches) != 1:
            raise AssertionError(f"missing opportunity vector {name}")
        ids[name] = matches[0]
    next_id, ended = {}, []
    for line in lines:
        parts = line.split()
        if len(parts) != 4:
            continue
        if parts[0] == ids["curID:vector"]:
            next_id[parts[1]] = int(parts[3])
        elif parts[0] == ids["numPacketsPerTo:vector"]:
            ended.append((parts[1], int(parts[3])))
    result = Counter((next_id[event] - 1, packets) for event, packets in ended)
    if any(owner not in range(count) or packets not in (0, 1)
           for owner, packets in result):
        raise AssertionError(f"unexpected completed opportunity: {result}")
    if any(result[(owner, 1)] != (10 if owner in (1, 2, 3) else 0)
           or result[(owner, 0)] == 0 for owner in range(count)):
        raise AssertionError(f"unexpected used/idle opportunity counts: {result}")
    return result


def capture(path, linktype):
    data = path.read_bytes()
    if data[:4] != b'\xd4\xc3\xb2\xa1' or len(data) < 24:
        raise AssertionError('expected little-endian microsecond PCAP')
    if struct.unpack_from('<I', data, 20)[0] != linktype:
        raise AssertionError('wrong link type')
    position = 24
    records = []
    while position < len(data):
        if position + 16 > len(data):
            raise AssertionError('truncated PCAP record')
        seconds, micros, size, wire = struct.unpack_from('<IIII', data, position)
        position += 16
        if size != wire or position + size > len(data):
            raise AssertionError('truncated packet')
        records.append((Decimal(seconds) + Decimal(micros) / 1000000,
                        data[position:position + size]))
        position += size
    return records


def reconcile(records, identities):
    """One observation of each sender's eight bytes per release; timestamps are µs."""
    found = {}
    for time, identity, data in records:
        if identity not in identities or data != SIGNAL:
            raise AssertionError(f'unexpected identity or data: {identity!r} {data.hex()}')
        candidates = [i for i, release in enumerate(RELEASES)
                      if release <= time < release + Decimal('0.001')]
        if len(candidates) != 1:
            raise AssertionError(f'reception outside release windows: {time}')
        key = (identity, candidates[0])
        if key in found:
            raise AssertionError(f'duplicate reception {key}')
        found[key] = time - RELEASES[candidates[0]]
    expected = {(identity, i) for identity in identities for i in range(len(RELEASES))}
    if set(found) != expected:
        raise AssertionError(f'missing receptions: {expected - set(found)}')
    ages = list(found.values())
    if DEADLINE in ages:
        raise AssertionError('1 us capture precision cannot classify a 300 us timestamp')
    jitter = [abs(found[(identity, i)] - found[(identity, i - 1)])
              for identity in identities for i in range(1, len(RELEASES))]
    return (min(ages), max(ages), sum(ages) / len(ages),
            sum(age > DEADLINE for age in ages), max(jitter))


def run(config, debug):
    with tempfile.TemporaryDirectory() as output:
        can = config == 'CanFd'
        command = ['rodas', '--debug' if debug else '--release', '-u', 'Cmdenv',
                   '-r', '0', f'--result-dir={output}']
        command += ['-f', 'can.ini'] if can else ['-c', config]
        subprocess.run(command, cwd=HERE, check=True, stdout=subprocess.DEVNULL)
        if can:
            records = []
            for time, frame in capture(Path(output) / 'received.pcap', 227):
                if len(frame) != 72 or frame[4:6] != b'\x08\x05':
                    raise AssertionError('expected an eight-byte CAN FD BRS record')
                records.append((time, struct.unpack_from('>I', frame)[0], frame[8:16]))
            result = reconcile(records, {0x100, 0x200, 0x300})
            scalar = (Path(output) / 'General-#0.sca').read_text()
            vector = Path(output) / 'General-#0.vec'
            for i in range(3):
                if f'scalar CanEdge.source[{i}].app[0] packetSent:count 10' not in scalar:
                    raise AssertionError(f'CAN source {i}: expected 10 sends')
                queued = samples(vector, f'CanEdge.source[{i}].can[0].queue',
                                 'incomingPacketLengths:vector')
                if queued != [(time, 64) for time in RELEASES]:
                    raise AssertionError(f'CAN source {i}: unexpected queue input {queued}')
            if 'scalar CanEdge.sink.app[0] packetReceived:count 30' not in scalar:
                raise AssertionError('CAN sink: expected 30 receives')
        else:
            vector = Path(output) / f'{config}-#0.vec'
            for node in range(3):
                sent = samples(vector, f'MultidropNetwork.node[{node}].app[0].io',
                               'packetSent:vector(packetBytes)')
                if sent != [(time, 8) for time in RELEASES]:
                    raise AssertionError(f'node {node}: unexpected releases {sent}')
            counts = opportunity_counts(vector, 4 if config == 'FourOpportunities' else 5)
            print(f'{config} completed opportunities (ID, packets): {dict(sorted(counts.items()))}')
            records = []
            for time, frame in capture(Path(output) / 'received-ethernet.pcap', 1):
                if len(frame) != 64 or frame[22:60] != bytes(38):
                    raise AssertionError('expected a padded 64-byte Ethernet MAC frame')
                records.append((time, frame[6:12], frame[14:22]))
            result = reconcile(records, {bytes.fromhex(f'02000000000{i}') for i in (1, 2, 3)})
        return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    for config in ('CanFd', 'FourOpportunities', 'FiveOpportunities'):
        low, high, mean, missed, jitter = run(config, args.debug)
        print(f'{config}: 30/30 receptions; age min/max/mean '
              f'{low * 1000000:.1f}/{high * 1000000:.1f}/{mean * 1000000:.1f} us; '
              f'{missed} over 300 us; max successive age change {jitter * 1000000:.1f} us '
              '(PCAP timestamps truncated to 1 us)')
