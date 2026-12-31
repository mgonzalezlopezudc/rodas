# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check real UDP wheel telemetry at the reassembly capacity boundary."""

import argparse
from decimal import Decimal
from pathlib import Path
import re
import struct
import subprocess
import tempfile

from check_policy import ROOT, expected_packets, require, vectors


NETWORK = '''
import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.ethernet.Eth100M;
import inet.node.ethernet.EthernetSwitch;
import inet.node.inet.StandardHost;
network BoundaryNetwork
{
    submodules:
        configurator: Ipv4NetworkConfigurator;
        client[2]: StandardHost;
        server: StandardHost;
        switch: EthernetSwitch;
    connections:
        client[0].ethg++ <--> Eth100M <--> switch.ethg++;
        client[1].ethg++ <--> Eth100M <--> switch.ethg++;
        server.ethg++ <--> Eth100M <--> switch.ethg++;
}
'''


def datagrams(path):
    destinations = {}
    discovery = 0
    with path.open('rb') as stream:
        header = stream.read(24)
        require(len(header) == 24, 'short pcap header')
        magic, _, _, _, _, _, link = struct.unpack('<IHHIIII', header)
        require(magic in (0xa1b2c3d4, 0xa1b23c4d) and link == 1, 'expected Ethernet pcap')
        while record := stream.read(16):
            require(len(record) == 16, 'short pcap record')
            _, _, size, original = struct.unpack('<IIII', record)
            frame = stream.read(size)
            require(len(frame) == size == original and size >= 34, 'short frame')
            if frame[12:14] != b'\x08\x00' or frame[23] != 17:
                continue
            require(frame[14] == 0x45 and not (int.from_bytes(frame[20:22], 'big') & 0x3fff),
                    'fragment or IP options')
            src, dst, length = struct.unpack_from('!HHH', frame, 34)
            require(8 <= length <= size - 34 and length + 20 == int.from_bytes(frame[16:18], 'big'),
                    'UDP length')
            if src == dst == 30490:
                discovery += 1
            else:
                require(src == dst == 30502, 'unexpected UDP port')
                destinations.setdefault(frame[30:34], []).append(frame[42:34 + length])
    require(discovery > 0, 'missing discovery traffic')
    return destinations


def restored_frames(packets):
    result = []
    for i in range(0, len(packets), 3):
        fragments = packets[i:i + 3]
        payload = b''.join(packet[20:] for packet in fragments)
        session = i // 3 + 1
        result.append((struct.pack('!HHIHHBBBB', 0x1234, 0x8001, len(payload) + 8,
                                   0, session, 1, 1, 2, 0) + payload).hex())
    return result


def check(mode, capacity):
    (ROOT / 'out').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / 'out') as folder:
        folder = Path(folder)
        (folder / 'BoundaryNetwork.ned').write_text(NETWORK)
        ini = folder / 'boundary.ini'
        ini.write_text('''[General]
network = BoundaryNetwork
sim-time-limit = 50ms
seed-set = 0
**.tcp.nagleEnabled = false
*.client[*].numApps = 1
*.server.numApps = 1
**.app[0].typename = "WheelSpeed"
*.server.app[0].provider = true
**.ipv4.arp.typename = "GlobalArp"
**.app[0].transport = "tp"
''')
        trace = folder / 'server.pcap'
        nedpath = ':'.join(str(ROOT / p) for p in (ROOT / '.nedfolders').read_text().splitlines())
        run = subprocess.run([
            ROOT / 'bin/rodas', f'--{mode}', '-u', 'Cmdenv', '-n', f'{nedpath}:{folder}',
            '-f', ini, '-r', '0', '--cmdenv-express-mode=false', f'--result-dir={folder}',
            '--**.checksumMode="computed"', '--**.fcsMode="computed"',
            '--**.app[0].traceTpHandoff=true',
            '--*.server.numPcapRecorders=1', '--*.server.pcapRecorder[0].fileFormat="pcap"',
            f'--*.server.pcapRecorder[0].pcapFile="{trace}"',
            f'--*.client[*].app[0].tpMaxPayloadBytes={capacity}',
        ], cwd=ROOT / 'examples/automotive/someip', stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True)
        require(run.returncode == 0, run.stdout[-4000:])
        expected = list(expected_packets())
        observed = datagrams(trace)
        require(len(observed) == 2, ('destinations', [ip.hex() for ip in observed]))
        for destination, packets in observed.items():
            require(0 < destination[0] < 224 and destination[-1] != 255, ('non-unicast destination', destination.hex()))
            require(packets == expected, ('datagrams', destination.hex(), len(packets)))
        vec, = folder.glob('*.vec')
        values = vectors(vec)
        server = 'BoundaryNetwork.server.app[0]'
        times = [Decimal(t) / 1000 for t in (25, 35, 45)]
        require(values[server, 'sampleCreated:vector'] == list(zip(times, [1, 2, 3])), 'source')
        require(values[server, 'subscriptionCount:vector'] == [(t, 2) for t in times], 'subscriptions')
        handoffs = re.findall(r'TP handoff (\S+) (\S+)', run.stdout)
        expected_handoffs = restored_frames(expected) if capacity >= 3012 else []
        for index in range(2):
            client = f'BoundaryNetwork.client[{index}].app[0]'
            actual_handoffs = [frame for module, frame in handoffs if module == client]
            require(actual_handoffs == expected_handoffs, ('handoffs', client, len(actual_handoffs)))
            accepted = [value for _, value in values.get((client, 'sampleAccepted:vector'), [])]
            require(accepted == ([1, 2, 3] if capacity >= 3012 else []), ('accepted', client, accepted))
        require(len(handoffs) == 2 * len(expected_handoffs), ('unexpected handoffs', len(handoffs)))
        print(f'PASS capacity={capacity} destinations=2 datagrams={sum(map(len, observed.values()))} '
              f'handoffs={len(handoffs)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('release', 'debug'), default='release')
    args = parser.parse_args()
    for capacity in (3011, 3012, 3013):
        check(args.mode, capacity)
