# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check simultaneous TSN shaping and PLCA loss with actual controller link outages."""
from decimal import Decimal as D

from check_tsn27 import PREFIX, run

QUEUE = PREFIX + 'client.eth[0].macLayer.queue.'


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def shaped(swap):
    options = []
    for i in (6, 7):
        dest = 13 - i if swap else i
        options.extend([f'--*.client.app[{i}].source.initialProductionOffset=1ms',
                        f'--*.client.app[{i}].source.productionInterval=simTime() < 1.4ms ? 50us : 1s',
                        f'--*.client.app[{i}].source.packetLength={92+i}B',
                        f'--*.client.app[{i}].io.destPort={1000+dest}'])
    v = run('release', 'tsn27', 'omnetpp.ini', 'Ats', options)
    first = {}
    sizes = {0: 100, 6: 99 if swap else 98, 7: 98 if swap else 99}
    for q, payload in sizes.items():
        queue = QUEUE + f'queue[{q}]'
        expected = 8 * (payload + 50)
        # Later singletons on other ports share classes 6 and 7.
        arrivals = v[queue, 'incomingPacketLengths:vector']
        departures = v[queue, 'outgoingPacketLengths:vector']
        burst = [(D(1000 + i * 50) / 10**6, expected) for i in range(9)]
        require(arrivals[:9] == burst, (q, arrivals))
        require([b for _, b in departures] == [b for _, b in arrivals], (q, departures))
        require(sum(b == expected for _, b in departures) == 9, (q, departures))
        sink = v[PREFIX + f'server.app[{q}].io', 'packetReceived:vector(packetBytes)']
        require([b for _, b in sink] == [payload] * 9, (q, sink))
        first[q] = departures[0][0]
        if q == 0:
            # 164 bytes charged at 2 Mbit/s, accounting for interference at each opportunity.
            for i, (t, _) in enumerate(departures):
                eligible = D(1000 + 656 * i) / 10**6
                require(eligible <= t < eligible + D('0.000041'), (i, t))
        else:
            require(departures[8][0] > D('0.002'), (q, departures))
    # Simultaneous release, strict priority and IFG. Account for 8 preamble and 12 gap bytes.
    bits7 = (sizes[7] + 50 + 20) * 8
    require(first == {7: D('0.001'), 6: D('0.001') + D(bits7) / 10**8, 0: D('0.00102696')}, first)
    for q, expected in ((7, -D('0.9') * bits7), (6, D('0.1') * bits7)):
        credits = v[QUEUE + f'transmissionSelectionAlgorithm[{q}]', 'numCredits:vector']
        at_switch = [c for t, c in credits if t == first[6]]
        require(len(at_switch) == 1 and abs(at_switch[0] - expected) < D('0.001'), (q, credits))
    print('PASS simultaneous shaping', swap, first)


def outage(name, end):
    v = run('release', 'edge', 'loss.ini', name)
    for i in range(3):
        node = f'MultidropNetwork.node[{i}]'
        beacons = [t for t, cmd in v[node + '.eth[0].plca', 'rxCmd:vector'] if cmd == 1]
        before = max(t for t in beacons if t < D('0.002005'))
        after = min(t for t in beacons if t >= end)
        require(not any(before < t < after for t in beacons), beacons)
        require(before > D('0.00198') and after < end + D('0.000020'), (before, after))
        expected = [(0, 0), (D(75 + 50*i) / 10**10, 1)]
        require(beacons[0] == expected[1][0], beacons[0])
        if name == 'BeaconLoss':
            expected.extend([(before + D('0.013009'), 0), (after, 1)])
        status = v[node + '.statusObserver', 'plcaStatus:vector']
        require(status == expected, (node, status, expected))
        require(any(t > D('0.020') for t in beacons), node)
    print('PASS', name)


if __name__ == '__main__':
    shaped(False)
    shaped(True)
    outage('BeaconLoss', D('0.018'))
    outage('ShortLoss', D('0.008'))
