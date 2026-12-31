# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check exact handoff of ascending and descending UDP wheel telemetry."""

import argparse
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import tempfile

from check_boundaries import restored_frames
from check_policy import ROOT, expected_packets, require, vectors


NETWORK = '''
import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.ethernet.Eth100M;
import inet.node.inet.StandardHost;
import inet.node.tsn.TsnSwitch;
network ReorderedWheelNetwork
{
    submodules:
        configurator: Ipv4NetworkConfigurator;
        client: StandardHost;
        server: StandardHost;
        switch: TsnSwitch;
    connections:
        client.ethg++ <--> Eth100M <--> switch.ethg++;
        server.ethg++ <--> Eth100M <--> switch.ethg++;
}
'''

CONFIG = '''
[General]
network = ReorderedWheelNetwork
sim-time-limit = 50ms
seed-set = 0
*.client.numApps = 1
*.server.numApps = 1
**.app[0].typename = "WheelSpeed"
*.server.app[0].provider = true
*.client.app[0].traceTpHandoff = true
*.client.app[0].tpMaxPayloadBytes = 3012
**.ipv4.arp.typename = "GlobalArp"
**.app[0].transport = "tp"
**.checksumMode = "computed"
**.fcsMode = "computed"

*.switch.eth[*].bitrate = 100Mbps
# At the second publication, hold the first span for 2 ms and the second for 1 ms.
# The client capture checks each actual arrival, including both undelayed controls.
*.switch.bridging.directionReverser.delayer.typename = "PacketDelayer"
*.switch.bridging.directionReverser.delayer.delay = simTime() >= 35ms && simTime() < 35.18ms ? 2ms : simTime() >= 35.18ms && simTime() < 35.25ms ? 1ms : 0ms

*.client.numPcapRecorders = 1
*.client.pcapRecorder[0].fileFormat = "pcap"
*.client.pcapRecorder[0].timePrecision = 9
*.client.pcapRecorder[0].sendingSignalNames = ""
cmdenv-express-mode = false
**.cmdenv-log-level = info
cmdenv-log-prefix = "%t|"
'''


def ingress(path):
    events = []
    with path.open('rb') as stream:
        magic, _, _, _, _, _, link = struct.unpack('<IHHIIII', stream.read(24))
        require(magic == 0xa1b23c4d and link == 1, 'expected nanosecond Ethernet pcap')
        while record := stream.read(16):
            seconds, nanos, size, original = struct.unpack('<IIII', record)
            frame = stream.read(size)
            require(len(frame) == size == original and size >= 14, 'short frame')
            if frame[12:14] != b'\x08\x00' or len(frame) < 34 or frame[23] != 17:
                continue
            require(frame[14] == 0x45 and not (int.from_bytes(frame[20:22], 'big') & 0x3fff),
                    'fragment or IP options')
            src, dst, length = struct.unpack_from('!HHH', frame, 34)
            require(8 <= length <= size - 34 and length + 20 == int.from_bytes(frame[16:18], 'big'),
                    'UDP length')
            if src == dst == 30490:
                continue
            require(src == dst == 30502, 'unexpected UDP port')
            events.append((Decimal(seconds) + Decimal(nanos).scaleb(-9), frame[42:34 + length]))
    return events


def check(mode):
    (ROOT / 'out').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / 'out') as folder:
        folder = Path(folder)
        (folder / 'ReorderedWheelNetwork.ned').write_text(NETWORK)
        ini = folder / 'reordered.ini'
        ini.write_text(CONFIG)
        trace = folder / 'client.pcap'
        nedpath = ':'.join(str(ROOT / p) for p in (ROOT / '.nedfolders').read_text().splitlines())
        run = subprocess.run([
            ROOT / 'bin/rodas', f'--{mode}', '-u', 'Cmdenv', '-n', f'{nedpath}:{folder}',
            '-f', ini, '-r', '0', f'--result-dir={folder}',
            f'--*.client.pcapRecorder[0].pcapFile="{trace}"',
        ], cwd=ROOT / 'examples/automotive/someip', stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True)
        require(run.returncode == 0, run.stdout[-4000:])

        expected = list(expected_packets())
        events = ingress(trace)
        order = (0, 1, 2, 5, 4, 3, 6, 7, 8)
        require([packet for _, packet in events] == [expected[index] for index in order],
                ('client ingress', [(time, packet[:20].hex()) for time, packet in events]))
        require(all(earlier[0] < later[0] for earlier, later in zip(events, events[1:])),
                'arrivals must be at distinct, increasing times')

        client = 'ReorderedWheelNetwork.client.app[0]'
        handoffs = [line.split('|TP handoff ', 1) for line in run.stdout.splitlines()
                    if '|TP handoff ' in line]
        require([message for _, message in handoffs] ==
                [f'{client} {frame}' for frame in restored_frames(expected)],
                ('handoff headers', [(time, message[:len(client) + 33]) for time, message in handoffs]))
        # There is no processing delay from Ethernet reception to the handoff in this scenario.
        # The PCAP timestamp may lose up to one nanosecond.
        handoff_times = [Decimal(time) for time, _ in handoffs]
        for handoff, (received, _) in zip(handoff_times, events[2::3]):
            require(received <= handoff < received + Decimal('1e-9'), ('handoff time', handoff, received))

        vec, = folder.glob('*.vec')
        require(vectors(vec).get((client, 'sampleAccepted:vector')) ==
                list(zip(handoff_times, (1, 2, 3))), 'accepted samples')
        print(f'PASS mode={mode} ingress={len(events)} orders=ascending,descending,ascending '
              f'handoffs={len(handoffs)} accepted=1,2,3')
        print('Handoff times (s): ' + ', '.join(map(str, handoff_times)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('release', 'debug'), default='release')
    check(parser.parse_args().mode)
