#!/usr/bin/env python3
"""Export the completed crossing recording made by record_crossing.py."""
import argparse
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('input', type=Path)
p.add_argument('--output', type=Path, default=Path(__file__).with_name('crossing-data.js'))
a = p.parse_args()
if 'Simulation time limit reached' not in (a.input / 'run.log').read_text():
    raise SystemExit('Run has not completed successfully')
samples = []
for step in ET.parse(a.input / 'positions.xml').getroot().findall('timestep'):
    cars = {v.get('id'): [float(v.get(k)) for k in ('x', 'y', 'angle', 'speed')] for v in step.findall('vehicle')}
    samples.append({'t': float(step.get('time')), 'cars': cars})
vectors = []
with (a.input / 'events.csv').open(newline='') as f:
    for r in csv.DictReader(f):
        if r['type'] == 'vector':
            points = [[float(t), float(v)] for t,v in zip(r['vectime'].split(), r['vecvalue'].split(), strict=True)]
            vectors.append({'module': r['module'], 'name': r['name'], 'points': points})
a.output.write_text('window.CROSSING_DATA = ' + json.dumps({'samples': samples, 'vectors': vectors}, separators=(',', ':')) + ';\n')
