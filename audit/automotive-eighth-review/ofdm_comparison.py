# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare the prepared extended INET build and a separately patched build."""

import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = """%%description:
Verify receive-start delays at 6 Mb/s on all three channel spacings.

%%includes:
#include "inet/physicallayer/wireless/ieee80211/mode/Ieee80211OfdmMode.h"

%%activity:
using Modes = inet::physicallayer::Ieee80211OfdmCompliantModes;
if (Modes::ofdmMode6MbpsCS20MHz.getPhyRxStartDelay() != SimTime(%d, SIMTIME_US) ||
    Modes::ofdmMode6MbpsCS10MHz.getPhyRxStartDelay() != SimTime(%d, SIMTIME_US) ||
    Modes::ofdmMode6MbpsCS5MHz.getPhyRxStartDelay() != SimTime(%d, SIMTIME_US))
    throw cRuntimeError("Unexpected OFDM receive-start delay");
EV << "All three delays matched" << endl;

%%contains: stdout
All three delays matched
"""


def check(framework, folder, source, expected=True):
    with tempfile.NamedTemporaryFile(mode="w", dir=folder, prefix="OfdmTiming", suffix=".test") as fixture:
        fixture.write(source)
        fixture.flush()
        result = subprocess.run([ROOT / "tests/run-test", fixture.name], cwd=ROOT, text=True,
                                env=dict(os.environ, MODE="release", INET_ROOT=str(framework)),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if expected:
        if result.returncode or "Aggregate result: PASS" not in result.stdout:
            raise RuntimeError(result.stdout)
    elif not result.returncode or any(f"edcaf[{i}].contention signal=backoffPeriodGenerated" not in result.stdout
                                     for i in range(4)):
        raise RuntimeError(result.stdout)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patched", type=Path)
    args = parser.parse_args()
    ocb = ROOT / "tests/protocol/wifi/itsg5/OcbEdca.test"
    source = ocb.read_text()
    assert source.count("256 + 32 + 13 + 49") == 1
    for framework, delays in [(Path(os.environ["INET_ROOT"]), (25, 49, 97)), (args.patched.resolve(), (20, 40, 80))]:
        check(framework, ROOT / "tests/unit", TEMPLATE % delays)
        print(framework, "20/10/5 MHz delays in µs", delays, flush=True)
        for delay in (49, 40):
            matches = delay == delays[1]
            check(framework, ocb.parent, source.replace("256 + 32 + 13 + 49", f"256 + 32 + 13 + {delay}"), matches)
            print("Draw at", 301 + delay, "µs", "passed" if matches else "rejected in all four categories", flush=True)
