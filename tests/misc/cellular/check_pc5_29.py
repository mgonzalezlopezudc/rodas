# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check bounded SCI bits, pool UPER and service negotiation at the PC5 boundary."""
import argparse
import subprocess
import tempfile
from check_sidelink import ROOT, require, run, select


def pack(fields):
    bits = ''.join(format(value, f'0{width}b') for value, width in fields if width)
    return (int(bits.ljust((len(bits) + 7) // 8 * 8, '0'), 2).to_bytes((len(bits) + 7) // 8, 'big').hex(), len(bits))


def main(mode):
    common = ['--*.pool.poolBitmap="1"', '--*.pool.sourcePreference=0']
    # Values independently encoded with pycrate, including boundary start RB.
    for encoded, channels, start in [('058000000000', 1, 0), ('058000000020', 2, 0),
                                     ('058000019020', 2, 100), ('058000042400', 1, 265)]:
        events = run(mode, 'Pc5', common + [f'--*.pool.rrcPoolUper="{encoded}"'])
        config, = select(events, 'rrc')
        require((int(config['subchannels']), int(config['startRb'])) == (channels, start), config)
        selection, = select(events, 'filter', tx='source')
        require(len(selection['pairs']) == 11 * channels, selection)
        wire, = select(events, 'scibits', tx='source')
        first, firstbits = pack([(2, 3), (0, 2 if channels == 2 else 0), (0, 5), (1, 4),
                                 (0, 2), (0, 2), (0, 1), (5, 5)])
        second, secondbits = pack([(0, 4), (1, 1), (0, 2), (0, 8), (65535, 16), (0, 1), (0, 2), (0, 1)])
        require((wire['first'], int(wire['firstBits']), wire['second'], int(wire['secondBits'])) ==
                (first, firstbits, second, secondbits), wire)
        require(len(select(events, 'delivered', tx='source', rx='destination')) == 1, events)
    events = run(mode, 'Pc5', common + ['--*.pool.destinationService=2', '--*.pool.destinationAcceptedServices="2 1"'])
    require(len(select(events, 'negotiation', tx='source', rx='destination', message='request')) == 1 and
            len(select(events, 'negotiation', tx='destination', rx='source', message='accept')) == 1 and
            len(select(events, 'delivered', tx='source', rx='destination')) == 1, events)
    events = run(mode, 'Pc5', common + ['--*.pool.destinationService=2'])
    require(len(select(events, 'negotiation', tx='destination', rx='source', message='reject')) == 1 and
            not select(events, 'delivered', tx='source', rx='destination'), events)
    # The waiting time consumes the original packet budget. At equality the
    # service times out before a data resource can be selected.
    for delay in (3, 20, 21):
        events = run(mode, 'Pc5', common + ['--*.pool.packetDelayBudget=20ms',
                                            f'--*.pool.serviceResponseDelay={delay}ms'])
        request, = select(events, 'negotiation', tx='source', rx='destination', service='1', message='request')
        accepts = select(events, 'negotiation', tx='destination', rx='source', service='1', message='accept')
        attempts = select(events, 'attempt', tx='source')
        delivered = select(events, 'delivered', tx='source', rx='destination')
        expired = select(events, 'drop', tx='source', reason='serviceTimeout')
        if delay == 3:
            response, = accepts
            attempt, = attempts
            arrival, = delivered
            require(abs(response['time'] - request['time'] - .003) < 1e-10 and
                    response['time'] < attempt['time'] <= arrival['time'] <= request['time'] + .020 and
                    not expired, events)
        else:
            timeout, = expired
            require(abs(timeout['time'] - request['time'] - .020) < 1e-10 and
                    not accepts and not attempts and not delivered, events)
    for encoded in ('058000000040', '058000042800', '058000000021', '0480000080'):
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run([ROOT / 'bin/rodas', f'--{mode}', '--simu5g', '-u', 'Cmdenv', '-c', 'Pc5', '-r', '0',
                                     f'--result-dir={folder}', '--*.numUe=0', f'--*.pool.rrcPoolUper="{encoded}"'],
                                    cwd=ROOT / 'integrations/simu5g/examples/braking', stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True)
        require(result.returncode != 0 and 'Unsupported or invalid SL-ResourcePool' in result.stdout, result.stdout[-3000:])
    print('PASS SCI bit packing, UPER pool and service negotiation')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('release', 'debug'), default='release')
    main(parser.parse_args().mode)
