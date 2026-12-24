#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the mixed-N01 negative controls against temporary release fixtures."""

import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/protocol/someip/SomeIpDiscovery.test"
# Vary the scenario while retaining the independent packet and timing checks.
CONTROLS = [
    (5, "239.255.0.1", "239.255.0.2", 8, "Wrong SD delivery address, port or time"),
    (5, "findInterval = 100ms", "findInterval = 90ms", 1, "Unexpected discovery phase time at index 1"),
    (5, "2,2,2,0,0 ! silent", "2,3,2,0,0 ! silent", 1, "Extra discovery transmission or delivery"),
    (8, "responseDelay = 5ms", "responseDelay = 6ms", 1, "Unexpected discovery phase time at index 1"),
]


def main():
    probe, ini = FIXTURE.read_text().split("%inifile: test.ini")
    with tempfile.TemporaryDirectory(dir=FIXTURE.parent, prefix=".discovery-") as work:
        path = Path(work) / FIXTURE.name
        for run, old, new, count, diagnostic in CONTROLS:
            if ini.count(old) != count:
                raise ValueError(f"Expected {count} matches for {old!r}")
            path.write_text(probe + "%inifile: test.ini" + ini.replace(old, new))
            result = subprocess.run([ROOT / "tests/run-test", "--runs", str(run), path],
                                    cwd=ROOT, env=dict(os.environ, MODE="release"),
                                    text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if result.returncode == 0 or diagnostic not in result.stdout:
                raise RuntimeError(f"Unexpected result for {new!r}\n{result.stdout}")
            print(f"mixed-N01 run {run} rejected {new!r} with {diagnostic!r}", flush=True)


if __name__ == "__main__":
    main()
