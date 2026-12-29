#!/usr/bin/env python3
"""Export recorded cellular-braking runs for the standalone replay.

Usage: python3 showcases/wireless/cellular/export.py out/cellular-xqq_4s9k
The input directory must contain summary.csv and CASE-SEED/{positions.xml,events.csv}.
"""
import argparse
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('input', type=Path)
parser.add_argument('--output', type=Path, default=Path(__file__).with_name('data.js'))
args = parser.parse_args()
runs = []
with (args.input / 'summary.csv').open(newline='') as f:
    for summary in csv.DictReader(f):
        folder = args.input / (summary['case'] + '-' + summary['seed'])
        samples = []
        for step in ET.parse(folder / 'positions.xml').getroot().findall('timestep'):
            samples.append({'t': float(step.get('time')), 'cars': {v.get('id'): [float(v.get('x')), float(v.get('speed'))] for v in step.findall('vehicle')}})
        vectors = []
        with (folder / 'events.csv').open(newline='') as events:
            for row in csv.DictReader(events):
                if row['type'] != 'vector':
                    continue
                times, values = row['vectime'].split(), row['vecvalue'].split()
                if len(times) != len(values):
                    raise ValueError(f"Mismatched vector lengths: {folder}, {row['module']}, {row['name']}")
                vectors.append({'module': row['module'], 'name': row['name'], 'points': [[float(t), float(v)] for t, v in zip(times, values)]})
        runs.append({'summary': summary, 'samples': samples, 'vectors': vectors})
args.output.write_text('window.CELLULAR_DATA = ' + json.dumps(runs, separators=(',', ':')) + ';\n')
