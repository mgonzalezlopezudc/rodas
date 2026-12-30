# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise the bounded RRC pool, service admission and SCI profile."""
import argparse
import subprocess
import tempfile
from check_sidelink import ROOT, require, run, select


def main(mode):
    common = ['--*.pool.poolBitmap="1"', '--*.pool.sourcePreference=0']
    for encoded, channels in [('0480000000', 1), ('0480000040', 2)]:
        events = run(mode, 'Pc5', common + [f'--*.pool.rrcPoolUper="{encoded}"'])
        config, = select(events, 'rrc')
        require(config['subchannels'] == str(channels) and config['sizePrb'] == '10', config)
        selection, = select(events, 'filter', tx='source')
        require(len(selection['pairs']) == 11 * channels, selection)
        sci, = select(events, 'sci', tx='source')
        require(sci['first'] == f'0305000064000{channels}000102ffff' and
                sci['second'] == '0801fffe00', sci)
        require(len(select(events, 'service', tx='source', rx='destination', action='established')) == 1, events)
        require(len(select(events, 'delivered', tx='source', rx='destination')) == 1, events)
        print('PASS RRC and SCI', encoded)
    events = run(mode, 'Pc5', common + ['--*.pool.destinationService=2'])
    require(len(select(events, 'service', tx='source', rx='destination', action='rejected')) == 1, events)
    require(not select(events, 'delivered', tx='source', rx='destination'), events)
    require(len(select(events, 'drop', tx='source', reason='noDelivery')) == 1, events)
    events = run(mode, 'Pc5', common + ['--*.pool.sourceService=0'])
    require(len(select(events, 'drop', tx='source', reason='noService')) == 1 and
            not select(events, 'attempt', tx='source'), events)
    print('PASS service rejection and disabled source')
    with tempfile.TemporaryDirectory() as folder:
        result = subprocess.run([ROOT / 'bin/rodas', f'--{mode}', '--simu5g', '-u', 'Cmdenv',
                                 '-c', 'Pc5', '-r', '0', f'--result-dir={folder}', '--*.numUe=0',
                                 '--*.pool.rrcPoolUper="0480000080"'],
                                cwd=ROOT / 'integrations/simu5g/examples/braking',
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        require(result.returncode != 0 and 'Unsupported or invalid SL-ResourcePool-r16 UPER profile' in result.stdout,
                result.stdout[-3000:])
    print('PASS unsupported RRC')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('release', 'debug'), default='release')
    main(parser.parse_args().mode)
