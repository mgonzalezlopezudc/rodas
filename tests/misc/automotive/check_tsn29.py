# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise two-way TSN paths and VLAN admission with distinct frame types."""
from decimal import Decimal as D

from check_tsn27 import PREFIX, run, values


def require_equal(label, actual, expected):
    if actual != expected:
        raise AssertionError((label, actual, expected))


def check_vlan(vlan, accepted):
    # Absence of both VLAN and PCP produces an untagged frame; VLAN 0 is priority tagged.
    fields = '' if vlan == -1 else f', vlan: {vlan}, pcp: '
    options = []
    for node, stream, pcp in (('client', 'c', 6), ('server', 's', 7)):
        spec = f'{{stream: "{stream}"{fields}{pcp if fields else ""}}}'
        options.append(f'--*.{node}.bridging.streamCoder.encoder.mapping=[{spec}]')
    options.append(f'--*.switch.bridging.vlanPolicy.inboundFilter.acceptedVlanIds={{"*": [{accepted}]}}')
    v = run('release', 'tsn29', 'omnetpp.ini', 'Allowed', options)
    policy = 'switch.bridging.vlanPolicy.inboundFilter'
    expected_sizes = [1024, 1104]
    require_equal((vlan, accepted, 'arrival'), values(v, policy, 'incomingPacketLengths'), expected_sizes)
    admitted = vlan == accepted
    require_equal((vlan, accepted, 'forward'), values(v, policy, 'outgoingPacketLengths'), expected_sizes if admitted else [])
    require_equal((vlan, accepted, 'drop'), values(v, policy, 'droppedPacketLengths'), [] if admitted else expected_sizes)
    for node, payload in (('client', 110), ('server', 100)):
        gate = f'{node}.bridging.streamFilter.ingress.gateFilter[0]'
        size = (payload + 28) * 8
        for signal in ('incomingPacketLengths', 'outgoingPacketLengths'):
            require_equal((vlan, accepted, gate, signal), values(v, gate, signal), [size] if admitted else [])
        require_equal((vlan, accepted, node, 'sink'), values(v, f'{node}.app[1].io', 'packetReceived:vector(packetBytes)'), [payload] if admitted else [])
    print('PASS VLAN', vlan, 'accept', accepted, flush=True)


def check_decoder_mismatch():
    option = '--*.client.bridging.streamCoder.decoder.mapping=[{stream: "s", packetFilter: expr(has(udp) && udp.destPort == 9999)}]'
    v = run('release', 'tsn29', 'omnetpp.ini', 'Allowed', [option])
    for signal in ('incomingPacketLengths', 'outgoingPacketLengths'):
        require_equal(signal, values(v, 'client.bridging.streamFilter.ingress.gateFilter[0]', signal), [])
    # The default path is deliberately enabled: a decoder miss bypasses this gate.
    require_equal('miss delivery', values(v, 'client.app[1].io', 'packetReceived:vector(packetBytes)'), [110])
    require_equal('reverse delivery', values(v, 'server.app[1].io', 'packetReceived:vector(packetBytes)'), [100])
    print('PASS decoder miss uses default path', flush=True)


def check_bridge_paths(oversize):
    options = [f'--*.client.app[{i}].source.packetLength={37+i}B' for i in range(64)]
    if oversize:
        options[-1] = '--*.client.app[63].source.packetLength=101B'
    v = run('release', 'tsn29', 'bridge.ini', 'Bridge64', options)
    for i in range(64):
        payload = 101 if oversize and i == 63 else 37 + i
        rejected = oversize and i == 63
        gate = f'switch.bridging.streamFilter.ingress.gateFilter[{i}]'
        size = (payload + 28) * 8
        require_equal((i, 'bridge arrival'), values(v, gate, 'incomingPacketLengths'), [size])
        require_equal((i, 'bridge admitted'), values(v, gate, 'outgoingPacketLengths'), [] if rejected else [size])
        require_equal((i, 'bridge dropped'), values(v, gate, 'droppedPacketLengths'), [size] if rejected else [])
        require_equal((i, 'sink'), values(v, f'server.app[{i}].io', 'packetReceived:vector(packetBytes)'), [] if rejected else [payload])
    print('PASS 64 bridge paths oversize', oversize, flush=True)


def check_bridge_128():
    options = [f'--*.client.app[{i}].source.packetLength={i+37}B' for i in range(128)]
    v = run('release', 'tsn29', 'bridge.ini', 'Bridge128', options)
    for i in range(128):
        gate = f'switch.bridging.streamFilter.ingress.gateFilter[{i}]'
        size = (i + 37 + 28) * 8
        for signal in ('incomingPacketLengths', 'outgoingPacketLengths'):
            require_equal((i, signal), values(v, gate, signal), [size])
        require_equal((i, 'sink'), values(v, f'server.app[{i}].io', 'packetReceived:vector(packetBytes)'), [i+37])
    print('PASS 128 bridge paths', flush=True)


def check_arbitration():
    options = ['--sim-time-limit=1.2ms']
    for i in (0, 6, 7):
        options.extend([f'--*.client.app[{i}].source.initialProductionOffset=1ms',
                        f'--*.client.app[{i}].source.productionInterval=simTime() < 1.015ms ? 5us : 1s',
                        f'--*.client.app[{i}].source.packetLength={70+i}B'])
    v = run('release', 'tsn27', 'omnetpp.ini', 'Ingress64', options)
    queues = {}
    for q, payload in ((1, 70), (6, 76), (7, 77)):
        base = PREFIX + f'client.eth[0].macLayer.queue.queue[{q}]'
        size = (payload + 50) * 8
        incoming = v[base, 'incomingPacketLengths:vector']
        require_equal((q, 'arrivals'), incoming, [(D('0.001') + D(i) * D('0.000005'), size) for i in range(4)])
        queues[q] = v[base, 'outgoingPacketLengths:vector']
        require_equal((q, 'departure lengths'), [x for _, x in queues[q]], [size] * (4 if q == 1 else 2))
    require_equal('first handoffs', [queues[7][0][0], queues[6][0][0], queues[1][0][0]],
                  [D('0.001'), D('0.00101176'), D('0.00102344')])
    require_equal('low queue departures', [t for t, _ in queues[1]],
                  [D('0.00102344') + i * D('0.0000112') for i in range(4)])
    assert queues[1][-1][0] < queues[6][1][0] < queues[7][1][0]
    for q in (6, 7):
        base = PREFIX + f'client.eth[0].macLayer.queue.transmissionSelectionAlgorithm[{q}]'
        credit = [c for t, c in v[base, 'numCredits:vector'] if t == queues[1][0][0]]
        if q == 6:
            assert len(credit) == 1 and credit[0] < 0, credit
        else:
            # Credit is a sample-and-hold vector; last sample at or before handoff applies.
            samples = [c for t, c in v[base, 'numCredits:vector'] if t <= queues[1][0][0]]
            assert samples and samples[-1] < 0, samples
    print('PASS CBS credit blocks backlogged classes while best effort drains', flush=True)


if __name__ == '__main__':
    for vlan in (-1, 0, 10):
        check_vlan(vlan, vlan)
        check_vlan(vlan, 11)
    check_decoder_mismatch()
    check_bridge_paths(False)
    check_bridge_paths(True)
    check_bridge_128()
    check_arbitration()
