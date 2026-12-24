# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the IEEE NGV padding expectations separately from the INET regression.

Exit nonzero on any deviation. Use the same packets, durations, CRC checks
and receivers as NgvPpdu.test. Each run has its own verdict.
"""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/protocol/wifi/itsg5/NgvPpdu.test"
# Initial data symbols and data bits per symbol for the six LDPC cases.
# Omit midambles and the extra LDPC symbol (IEEE 802.11-2024, 32.4.3).
CASES = [(144, 26), (145, 26), (72, 52), (73, 52), (47, 104), (48, 104)]


def check(number):
    symbols, bits = CASES[number]
    length, pad = divmod(symbols * bits - 16, 8)
    source = FIXTURE.read_text()
    for field, value in (("input->psduBytes", length), ("input->phyPadBits", pad)):
        if source.count(field) != 1:
            raise ValueError(f"Expected one comparison of {field}")
        source = source.replace(field, str(value))
    with tempfile.NamedTemporaryFile(mode="w", prefix="NgvPadding", suffix=".test", dir=FIXTURE.parent) as tmp:
        tmp.write(source)
        tmp.flush()
        result = subprocess.run([ROOT / "tests/run-test", "--runs", str(number), tmp.name], cwd=ROOT,
                                env=dict(os.environ, MODE="release"), text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        if "Unexpected NGV PSDU length or PHY padding" not in result.stdout:
            raise RuntimeError(result.stdout)
    elif "Verified 1 run(s)" not in result.stdout:
        raise RuntimeError(result.stdout)
    print(f"Run {number} expected {length} bytes + {pad} bits, {'FAIL' if result.returncode else 'PASS'}", flush=True)
    return result.returncode == 0


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(check, range(len(CASES))))
    raise SystemExit(0 if all(results) else 1)
