# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run signed IVIM controls and decode the publisher's actual UPER payloads.

Requires Pycrate; activate the RODAS environment and build the release library.
The trace contains the payload before the simulation signature envelope.
"""
from pathlib import Path
import subprocess
import tempfile
from pycrate_asn1dir import ITS_IS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
pdu = ITS_IS.IVIM_PDU_Descriptions.IVIM


def samples(folder):
    ids, values = {}, {}
    path, = folder.glob('*.vec')
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) == 5 and parts[0] == 'vector' and parts[2] in ('Roadwork.east.advice', 'Roadwork.west.advice'):
            key = parts[2] + '.' + parts[3].split(':')[0]
            ids[parts[1]] = key
            values[key] = []
        elif len(parts) == 4 and parts[0] in ids:
            values[ids[parts[0]]].append(float(parts[3]))
    return values


for config in ('SignedIvim', 'SignedIvimDenied'):
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        subprocess.run([str(ROOT / 'bin/rodas'), '--release', '-u', 'Cmdenv', '-c', config,
                        '-r', '0', '--result-dir=' + temp], cwd=HERE, check=True, stdout=subprocess.DEVNULL)
        vectors = samples(folder)
        for car in ('east', 'west'):
            assert vectors['Roadwork.' + car + '.advice.accepted'] == ([0, 0, 1] if config == 'SignedIvim' else [])
        assert vectors['Roadwork.west.advice.activeLimit'] == ([2.78, -1] if config == 'SignedIvim' else [])
        assert vectors['Roadwork.east.advice.activeLimit'] == []
        lines = (folder / 'ivim-payloads.hex').read_text().splitlines()
        assert len(lines) == 4
        for line, status, first_speed in zip(lines, (0, 1, 2, 1), (22, 14, 14, 14)):
            pdu.from_uper(bytes.fromhex(line))
            v = pdu.get_val()
            assert v['header'] == {'protocolVersion': 2, 'messageID': 6, 'stationID': 100}
            assert v['ivi']['mandatory']['iviStatus'] == status
            glc = v['ivi']['optional'][0][1]
            assert glc['referencePosition']['latitude'] == 404000000
            assert glc['referencePosition']['longitude'] == -37000000
            giv = v['ivi']['optional'][1][1][0]
            assert giv['direction'] == 1
            assert [x['code'][1]['value'] for x in giv['roadSignCodes']] == [first_speed, 10]
        print(config, 'accepted, limits and four Pycrate-decoded payloads verified')
