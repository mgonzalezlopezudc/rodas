#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Record MecPerception for the replay after sourcing the project setenv."""

import argparse
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "integrations/simu5g/examples/braking"))
from cooperation import record

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path)
folder = parser.parse_args().output.resolve()
folder.parent.mkdir(parents=True, exist_ok=True)
record(folder, "MecPerception")
print(folder)
