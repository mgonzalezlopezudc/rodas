# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare a fresh native pool query to the adapter's bounded capacity table."""
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[3]
source = (root / 'integrations/simu5g/src/rodas/cellular/Mode2Pool.cc').read_text()
native = subprocess.check_output([sys.argv[1]], text=True)
capacities = {}
for line in native.splitlines():
    flag, mcs, capacity = map(int, line.split())
    if flag not in (0, 1) or not 0 <= mcs <= 28 or (flag, mcs) in capacities or capacity <= 0:
        raise ValueError(f'Invalid pool observation: {line}')
    capacities[flag, mcs] = capacity
for flag, name in [(0, 'withoutPsfch'), (1, 'withPsfch')]:
    match = re.search(rf'{name}\[\] = \{{([^}}]+)\}};', source)
    if match is None:
        raise ValueError(f'Missing adapter table {name}')
    actual = [int(value) for value in match.group(1).split(',')]
    expected = [capacities[flag, mcs] for mcs in range(29)]
    if len(actual) != 29 or actual != expected:
        raise ValueError(f'{name}: adapter {actual}, native {expected}')
    print(f'PASS {name}: {len(actual)} native capacities match')
