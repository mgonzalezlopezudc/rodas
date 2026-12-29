# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise end-station stream admission, eight classes, ATS, and fixed clocks."""
import argparse
from decimal import Decimal
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
PREFIX = 'TsnLinearNetwork.'


def run(mode, example, ini, config, options=()):
    with tempfile.TemporaryDirectory() as output:
        subprocess.run([str(ROOT / 'bin/rodas'), f'--{mode}', '-u', 'Cmdenv',
                        '-f', ini, '-c', config, '-r', '0', f'--result-dir={output}',
                        *options], cwd=ROOT / 'examples/automotive' / example,
                       stdout=subprocess.DEVNULL, check=True)
        ids, vectors = {}, {}
        with (Path(output) / f'{config}-#0.vec').open() as records:
            for line in records:
                fields = line.split()
                if len(fields) == 5 and fields[0] == 'vector' and fields[4] == 'ETV':
                    ids[fields[1]] = (fields[2], fields[3])
                    vectors[ids[fields[1]]] = []
                elif fields and fields[0] in ids:
                    vectors[ids[fields[0]]].append((Decimal(fields[2]), Decimal(fields[3])))
        return vectors


def values(v, module, signal):
    return [value for _, value in v[PREFIX + module, signal if ':vector' in signal else signal + ':vector']]


def check_ingress(v, oversized):
    for i in range(64):
        base = f'server.bridging.streamFilter.ingress.gateFilter[{i}]'
        reject = oversized and i == 63
        length = 1032 if reject else 1024
        assert values(v, base, 'incomingPacketLengths') == [length], (i, 'arrival')
        assert values(v, base, 'outgoingPacketLengths') == ([] if reject else [length]), (i, 'admission')
        assert values(v, base, 'droppedPacketLengths') == ([length] if reject else []), (i, 'drop')
        assert values(v, f'server.app[{i}].io', 'packetReceived:vector(packetBytes)') == ([] if reject else [100]), (i, 'delivery')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('release', 'debug'), default='release')
    args = parser.parse_args()
    v = run(args.mode, 'tsn27', 'omnetpp.ini', 'Ingress64')
    check_ingress(v, False)
    # INET's recommended mapping swaps PCP 0 and 1 for eight classes.
    for q in range(8):
        assert values(v, f'client.eth[0].macLayer.queue.queue[{q}]', 'incomingPacketLengths') == [1200] * 8, q
    check_ingress(run(args.mode, 'tsn27', 'omnetpp.ini', 'Oversize'), True)
    v = run(args.mode, 'tsn27', 'omnetpp.ini', 'CbsBurst')
    for index in (6, 7):
        q = PREFIX + f'client.eth[0].macLayer.queue.queue[{index}]'
        incoming = v[q, 'incomingPacketLengths:vector']
        outgoing = v[q, 'outgoingPacketLengths:vector']
        assert len(incoming) == len(outgoing) and len(incoming) >= 16, (index, len(incoming), len(outgoing))
        assert all(size == 1200 for _, size in outgoing)
        assert outgoing[9][0] > incoming[9][0] + Decimal('0.0004'), (index, incoming, outgoing)
    v = run(args.mode, 'tsn27', 'omnetpp.ini', 'Ats')
    q = PREFIX + 'client.eth[0].macLayer.queue.queue[0]'
    incoming = v[q, 'incomingPacketLengths:vector']
    outgoing = v[q, 'outgoingPacketLengths:vector']
    assert len(incoming) == len(outgoing) == 9
    assert [t for t, _ in incoming] == [Decimal('0.001') + i * Decimal('0.00005') for i in range(9)]
    assert all(outgoing[i][0] - outgoing[i-1][0] >= Decimal('0.000654') for i in range(1, 9))
    assert values(v, 'server.app[0].io', 'packetReceived:vector(packetBytes)') == [100] * 9
    clock = run(args.mode, 'backbone', 'failover.ini', 'ScriptedFailover', [
        '--sim-time-limit=310ms', '--*.timingFault.script=xml("<script/>")',
        '--*.zone.gptp.domain[*].pdelayInterval=100ms', '--**.vector-recording=true',
    ])
    for domain in range(2):
        base = f'FailoverNetwork.zone.gptp.domain[{domain}]'
        delays = clock[base, 'pdelay:vector']
        assert delays[:3] == [(Decimal(t), Decimal('5e-8')) for t in
                               ('0.00002026', '0.10002026', '0.20002026')], delays
        offsets = clock[base + '.clockServo', 'syncOffset:vector']
        assert [t for t, _ in offsets] == [Decimal('0.12501493'), Decimal('0.25001493')], offsets
    print('64 streams, SDU boundary, 8 queues, CBS, ATS and fixed-role peer delay passed')


if __name__ == '__main__':
    main()
