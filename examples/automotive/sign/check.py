#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare a fixed physical sign with timely and late private radio advice."""
import csv
import subprocess
import tempfile
from pathlib import Path
if not __debug__:
    raise SystemExit("Run without Python optimization")
HERE = Path(__file__).resolve().parent

def require(value, message):
    if not value:
        raise ValueError(message)

def run(case, root):
    folder = root / case
    folder.mkdir()
    log = folder / 'run.log'
    with log.open('w') as stream:
        subprocess.run(['rodas', '--release', '-u', 'Cmdenv', '-c', case, '-r', '0', '--result-dir='+str(folder)], cwd=HERE, stdout=stream, stderr=subprocess.STDOUT, check=True)
    text = log.read_text()
    require('Simulation time limit reached -- at t=10s' in text, case + ': termination')
    vec = folder / (case+'-#0.vec')
    runid, = [s[4:] for s in vec.with_suffix('.sca').read_text().splitlines() if s.startswith('run ')]
    require(runid.startswith(case+'-0-') and 'Assigned runID='+runid in text, case+': identity')
    out = folder/'vectors.csv'
    subprocess.run(['opp_scavetool','export','-F','CSV-R','-o',out,vec],check=True,stdout=subprocess.DEVNULL)
    vectors = {}
    with out.open() as stream:
        for row in csv.DictReader(stream):
            if row['type'] != 'vector': continue
            require(row['run'] == runid, case+': mixed results')
            key = row['module'], row['name'].split(':')[0]
            require(key not in vectors, case+': duplicate vector')
            vectors[key] = list(zip(map(float,row['vectime'].split()),map(float,row['vecvalue'].split()),strict=True))
    return vectors

def main():
    with tempfile.TemporaryDirectory(prefix='rodas-sign-') as tmp:
        results = {case:run(case,Path(tmp)) for case in ('Timely','Late','SignOnly')}
    entries = {}
    for case, v in results.items():
        physical = 'SignComparison.east.physical'
        recognized, = v[physical,'recognized']
        entry, = v[physical,'entrySpeed']
        require(recognized[0] < entry[0] and 0 <= entry[1] <= recognized[1], case+': physical sign')
        advice = v['SignComparison.east.advice','activeLimit']
        if case == 'SignOnly': require(not advice, 'SignOnly: received advice')
        else:
            require(len(advice)==2 and advice[0][1]==4 and advice[1][1]==-1, case+': advice lifecycle')
            require(advice[0][0] < recognized[0] if case == 'Timely' else advice[0][0] > recognized[0], case+': advice timing')
            require(8 < advice[1][0] < 8.1, case+': advice withdrawal')
            speeds = dict(v['SignComparison.east.advice','vehicleSpeed'])
            require(all(abs(speeds[t]-4)<1e-9 for t in (8.1, 8.5, 9.0)), case+': physical sign after radio cancellation')
        entries[case] = entry[1]
        print(case, 'recognition', recognized, 'entry', entry, 'advice', advice)
    require(entries['Timely'] < entries['Late'] and entries['Late'] == entries['SignOnly'], 'entry speed comparison')

if __name__ == '__main__': main()
