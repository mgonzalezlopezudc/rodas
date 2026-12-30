# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise the bounded PC5-S abstraction, RB placement and SCI resource fields."""
import argparse
import subprocess
import tempfile
from pathlib import Path
from check_sidelink import ROOT, require, run, select


def codec():
    # PSCCH starts the first resource; the 1-A FRIV names the second.
    source = r'''
#include "integrations/simu5g/src/rodas/cellular/Pc5SciBits.h"
#include <stdexcept>
using inet::Pc5SciBits;
int main() {
    auto b = Pc5SciBits::encodeFirst({3,100,5,0,1,1,31}, 2, false, false);
    if (b.pos != 24 || b.bytes[0] != 0x4f || b.bytes[1] != 0xc4 || b.bytes[2] != 0x05) return 1;
    auto f = Pc5SciBits::decodeFirst(b, 2, false, 0);
    if (f.start != 0 || f.length != 1 || f.nextStart != 1 || f.offset != 31) return 2;
    auto c = Pc5SciBits::encodeFirst({1,0,0,0,2,0,1}, 2, false, false);
    auto g = Pc5SciBits::decodeFirst(c, 2, false, 0);
    if (g.length != 2 || g.nextStart != 0 || g.offset != 1) return 3;
    try { Pc5SciBits::decodeFirst(c, 2, false, 1); return 4; }
    catch (const std::invalid_argument&) {}
    try { Pc5SciBits::encodeFirst({1,0,0,0,1,1,0}, 2, false, false); return 5; }
    catch (const std::invalid_argument&) {}
}
'''
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / 'probe.cc'
        exe = Path(folder) / 'probe'
        src.write_text(source)
        subprocess.run(['c++', '-std=c++17', '-I', str(ROOT), str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)


def main(mode):
    codec()
    base = ['--*.pool.poolBitmap="1"', '--*.pool.sourcePreference=1',
            '--*.pool.rrcPoolUper="058000019020"', '--*.pool.sourcePqi=7']
    events = run(mode, 'Pc5', base + ['--*.pool.destinationAcceptedPqi=7', '--*.pool.serviceResponseDelay=3ms'])
    request, = select(events, 'pc5s', tx='source', rx='destination', message='request')
    accept, = select(events, 'pc5s', tx='destination', rx='source', message='accept')
    chosen, = select(events, 'selected', tx='source', attempt='0')
    require((request['service'], request['pfi'], request['pqi']) == ('1', '1', '7') and
            (accept['service'], accept['pfi'], accept['pqi']) == ('1', '1', '7') and
            request['transaction'] == accept['transaction'] and
            abs(accept['time'] - request['time'] - .003) < 1e-10, (request, accept))
    require((chosen['subchannel'], chosen['startRb']) == ('1', '110') and
            len(select(events, 'delivered', tx='source', rx='destination')) == 1, events)
    events = run(mode, 'Pc5', base + ['--*.pool.destinationAcceptedPqi=8'])
    require(len(select(events, 'pc5s', tx='destination', rx='source', message='reject', pqi='7')) == 1 and
            not select(events, 'delivered', tx='source', rx='destination'), events)
    events = run(mode, 'Pc5', base + ['--*.pool.packetDelayBudget=20ms', '--*.pool.serviceResponseDelay=20ms'])
    request, = select(events, 'pc5s', tx='source', rx='destination', message='request')
    timeout, = select(events, 'pc5s', tx='source', rx='destination', message='timeout')
    require(abs(timeout['time'] - request['time'] - .020) < 1e-10 and
            not select(events, 'pc5s', tx='destination', rx='source', message='accept') and
            not select(events, 'attempt', tx='source'), events)
    events = run(mode, 'Pc5', base + ['--*.pool.packetDelayBudget=20ms', '--*.pool.serviceResponseDelay=3ms',
                                     '--*.pool.serviceResponseLoss=true'])
    request, = select(events, 'pc5s', tx='source', rx='destination', message='request')
    timeout, = select(events, 'pc5s', tx='source', rx='destination', message='timeout')
    require(timeout['transaction'] == request['transaction'] and
            abs(timeout['time'] - request['time'] - .020) < 1e-10 and
            not select(events, 'pc5s', tx='destination', rx='source', message='accept') and
            not select(events, 'attempt', tx='source'), events)
    print('PASS PC5 signaling abstraction, RB placement and two-resource SCI codec')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('release', 'debug'), default='release')
    main(parser.parse_args().mode)
