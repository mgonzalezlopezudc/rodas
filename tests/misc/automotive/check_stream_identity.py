# SPDX-License-Identifier: LGPL-3.0-or-later
"""Distinguish 64 configured paths by length and exercise meter refill."""
from decimal import Decimal
from check_tsn27 import PREFIX, run, values

INGRESS = 'server.bridging.streamFilter.ingress.'
RECEIVED = 'packetReceived:vector(packetBytes)'


def expect(label, observed, expected):
    if observed != expected:
        raise AssertionError((label, observed, expected))


def check_paths():
    options = [f'--*.client.app[{i}].source.packetLength={37+i}B' for i in range(64)]
    v = run('release', 'tsn27', 'omnetpp.ini', 'Ingress64', options)
    for i in range(64):
        gate = INGRESS + f'gateFilter[{i}]'
        for signal in ('incomingPacketLengths', 'outgoingPacketLengths'):
            expect((gate, signal), values(v, gate, signal), [(37+i+28)*8])
        expect(gate, values(v, gate, 'droppedPacketLengths'), [])
        expect(i, values(v, f'server.app[{i}].io', RECEIVED), [37+i])
    for pcp, q in enumerate((1, 0, 2, 3, 4, 5, 6, 7)):
        queue = f'client.eth[0].macLayer.queue.queue[{q}]'
        expect(queue, values(v, queue, 'incomingPacketLengths'),
               [(37+i+50)*8 for i in range(pcp, 64, 8)])


def check_burst(rate):
    options = ['--*.client.app[0].source.productionInterval=simTime() < 1.01ms ? 50us : (simTime() < 1.1ms ? 500us : 1s)',
               f'--*.server.bridging.streamFilter.ingress.meter[0].committedInformationRate={rate}Mbps']
    v = run('release', 'tsn27', 'omnetpp.ini', 'Ingress64', options)
    gate = PREFIX + INGRESS + 'gateFilter[0]'
    target = PREFIX + INGRESS + 'filter[0]'
    first = v[gate, 'incomingPacketLengths:vector'][0][0]
    arrivals = [(first + Decimal(us)/1000000, 1024) for us in (0, 50, 550)]
    for module, signal in ((gate, 'incoming'), (gate, 'outgoing'), (target, 'incoming')):
        expect((module, signal), v[module, signal + 'PacketLengths:vector'], arrivals)
    accepted = arrivals[::2] if rate == 10 else arrivals
    dropped = arrivals[1:2] if rate == 10 else []
    expect(rate, v[target, 'outgoingPacketLengths:vector'], accepted)
    expect(rate, v[target, 'droppedPacketLengths:vector'], dropped)
    expect(rate, v[target, 'labelRejected:vector'], [(t, 1) for t, _ in dropped])
    expect(rate, v[PREFIX + 'server.app[0].io', RECEIVED], [(t, 100) for t, _ in accepted])


if __name__ == '__main__':
    check_paths()
    check_burst(10)
    check_burst(25)
