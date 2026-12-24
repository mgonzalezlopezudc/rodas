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


def padding(framework, original):
    fixture = ROOT / "tests/protocol/wifi/itsg5/NgvPpdu.test"
    source = fixture.read_text()
    # The original header does not have packet metadata. Compare the same
    # lengths on both trees and leave the metadata check to the main test.
    start = source.index("                    const int mpduBytes")
    stop = source.index("                    const int legacyLength", start)
    source = source[:start] + source[stop:]
    for number, (symbols, bits, mpdu) in enumerate([(144, 26, 466), (145, 26, 467), (72, 52, 466),
                                                    (73, 52, 467), (47, 104, 609), (48, 104, 610)]):
        length, pad = divmod(symbols * bits - 16, 8)
        expected = not original or length == mpdu
        probe = source.replace("input->psduBytes", str(length)).replace("input->phyPadBits", str(pad))
        with tempfile.NamedTemporaryFile(mode="w", dir=fixture.parent, prefix="Padding", suffix=".test") as tmp:
            tmp.write(probe)
            tmp.flush()
            result = subprocess.run([ROOT / "tests/run-test", "--runs", str(number), tmp.name], cwd=ROOT, text=True,
                                    env=dict(os.environ, MODE="release", INET_ROOT=str(framework)),
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if expected:
            if result.returncode or "Verified 1 run(s)" not in result.stdout:
                raise RuntimeError(result.stdout)
        elif not result.returncode or "Unexpected NGV PSDU length or PHY padding" not in result.stdout:
            raise RuntimeError(result.stdout)
        print(framework, "run", number, length, "bytes", pad, "bits", "matched" if expected else "rejected", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Original extended INET build before wireless corrections")
    args = parser.parse_args()
    ocb = ROOT / "tests/protocol/wifi/itsg5/OcbEdca.test"
    source = ocb.read_text()
    if source.count("256 + 32 + 13 + 40") != 1:
        raise ValueError("Missing OCB timeout comparison")
    for framework, delays in [(args.original.resolve(), (25, 49, 97)), (Path(os.environ["INET_ROOT"]), (20, 40, 80))]:
        check(framework, ROOT / "tests/unit", TEMPLATE % delays)
        print(framework, "20/10/5 MHz delays in µs", delays, flush=True)
        for delay in (49, 40):
            matches = delay == delays[1]
            check(framework, ocb.parent, source.replace("256 + 32 + 13 + 40", f"256 + 32 + 13 + {delay}"), matches)
            print("Draw at", 301 + delay, "µs", "passed" if matches else "rejected in all four categories", flush=True)
        padding(framework, delays[1] == 49)
