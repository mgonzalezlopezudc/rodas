# SPDX-License-Identifier: LGPL-3.0-or-later
"""Generate the stream tables for the five- and ten-port bridge examples."""
from pathlib import Path


def configuration(ports, streams):
    template = Path(__file__).with_name("scale.ini")
    yield f'include {template}'
    yield '[Config Streams]'
    yield 'extends = Scale'
    yield f'*.ports = {ports}'
    yield f'*.client.numApps = {streams}'
    yield f'*.server.numApps = {streams}'
    for i in range(streams):
        yield f'*.client.app[{i}].source.initialProductionOffset = {1000 + 100*i}us'
        yield f'*.client.app[{i}].source.packetLength = {i + 37}B'
        yield f'*.client.app[{i}].io.destPort = {1000 + i}'
        yield f'*.server.app[{i}].io.localPort = {1000 + i}'
    identities = ', '.join(f'{{stream: "s{i}", packetFilter: expr(has(udp) && udp.destPort == {1000+i})}}'
                           for i in range(streams))
    encodings = ', '.join(f'{{stream: "s{i}", pcp: {i % 8}}}' for i in range(streams))
    paths = ', '.join(f's{i}: {i}' for i in range(streams))
    yield f'*.client.bridging.streamIdentifier.identifier.mapping = [{identities}]'
    yield f'*.client.bridging.streamCoder.encoder.mapping = [{encodings}]'
    for node in ('switch', 'server'):
        yield f'*.{node}.bridging.streamCoder.decoder.mapping = [{identities}]'
        yield f'*.{node}.bridging.streamFilter.ingress.numStreams = {streams}'
        yield f'*.{node}.bridging.streamFilter.ingress.classifier.mapping = {{{paths}}}'


if __name__ == '__main__':
    for ports, streams in ((5, 192), (10, 256)):
        Path(f'bridge-{ports}.ini').write_text('\n'.join(configuration(ports, streams)) + '\n')
