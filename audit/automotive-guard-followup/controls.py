# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the CAN controller test on both sides of its 3 ms observation deadline."""

import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/protocol/can/Iso11898ControllerDecisions.test"
EARLY = "reason: simulation ended before all meanwhile windows closed"


def check(mode, limit_us):
    original = FIXTURE.read_text()
    setting = "sim-time-limit = 4ms"
    if original.count(setting) != 1:
        raise ValueError(f"Expected one {setting} in {FIXTURE}")
    with tempfile.NamedTemporaryFile(
        "w", dir=FIXTURE.parent, suffix=".test", prefix="Guard"
    ) as tmp:
        tmp.write(original.replace(setting, f"sim-time-limit = {limit_us}us"))
        tmp.flush()
        result = subprocess.run(
            [ROOT / "tests/run-test", "--runs", "0", tmp.name],
            cwd=ROOT,
            check=False,
            env=dict(os.environ, MODE=mode),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    if limit_us < 3000:
        matched = result.returncode == 1 and EARLY in result.stdout
    else:
        matched = result.returncode == 0 and "Verified 1 run(s)" in result.stdout
    if not matched:
        raise RuntimeError(f"{mode} {limit_us} us: {result.stdout[-1800:]}")
    print(mode, limit_us, "us", EARLY if limit_us < 3000 else "PASS", flush=True)


if __name__ == "__main__":
    for mode in ("release", "debug"):
        for limit in (100, 2999, 3000, 3001):
            check(mode, limit)
