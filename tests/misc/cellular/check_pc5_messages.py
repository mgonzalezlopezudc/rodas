# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check selected TS 24.587 message octets and the simulated wire trace."""
import argparse
import subprocess
import tempfile
from pathlib import Path
from check_sidelink import ROOT, require, run, select


def main(mode):
    program = r'''
#include "integrations/simu5g/src/rodas/cellular/Pc5Messages.h"
using M = inet::Pc5Messages;
int main() {
 M::Bytes a{1,7,4,0,0,0,1,2,0,1,2,0,0,0};
 M::Bytes b{2,8,2,0,3,0,11,1,32,65,4,0,0,0,1,1,1,21,0};
 M::Bytes c{3,9,111};
 if (M::encode({1,7,1,1,0,0}) != a || M::decode(a).service != 1) return 1;
 if (M::encode({2,8,1,3,21,0}) != b || M::decode(b).pqi != 21) return 2;
 if (M::encode({3,9,0,0,0,111}) != c || M::decode(c).cause != 111) return 3;
 a[2] = 3;
 try { M::decode(a); return 4; } catch (const std::invalid_argument&) {}
 b.pop_back();
 try { M::decode(b); return 5; } catch (const std::invalid_argument&) {}
}
'''
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / 'probe.cc'
        exe = Path(folder) / 'probe'
        src.write_text(program)
        subprocess.run(['c++', '-std=c++17', '-I', str(ROOT), str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
    opts = ['--*.pool.serializedPc5=true', '--*.pool.sourcePqi=21', '--*.pool.destinationAcceptedPqi=21']
    events = run(mode, 'Pc5', opts)
    request, = select(events, 'pc5wire', tx='source', rx='destination')
    accept, = select(events, 'pc5wire', tx='destination', rx='source')
    require(request['bytes'] == '0101040000000102000102000000' and
            accept['bytes'] == '0200020003000b012041040000000101011500', (request, accept))
    events = run(mode, 'Pc5', ['--*.pool.serializedPc5=true', '--*.pool.sourcePqi=21', '--*.pool.destinationAcceptedPqi=22'])
    reject, = select(events, 'pc5wire', tx='destination', rx='source')
    require(reject['bytes'] == '03006f' and not select(events, 'delivered', tx='source', rx='destination'), reject)
    print('PASS bounded PC5-S message vectors and simulation trace')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('release', 'debug'), default='release')
    main(parser.parse_args().mode)
