# SPDX-License-Identifier: LGPL-3.0-or-later
"""Challenge transport and wireless fixtures in temporary release builds."""
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]
CONTROLS = {
    "mixed-021": ("Iso15765FlowControlAndTimers", "delay->setDelay(0.006)", "delay->setDelay(0.004)", "assertion failed"),
    "mixed-025": ("Iso15765InternalLoopback", "cfCompletion = simTime();", "cfCompletion = simTime() + SimTime(1, SIMTIME_US);",
                  "Next CF requested before completion plus STmin"),
    "mixed-034": ("Iso15765SingleAndMultiFrame", "pending->push_back(c.event.treeId);",
                  "pending->push_back(pending->empty() ? c.event.treeId : -1);", "needs at least"),
    "mixed-058": ("LinUnconditional", "c.event.time == SIMTIME_ZERO", "c.event.time == SimTime(100, SIMTIME_US)", "assertion failed"),
    "mixed-070": ("SomeIpDiscovery", "firstSession + i", "firstSession + i + 10", "needs at least"),
    "radio-101": ("ItsG5DccAirtime", ".nth(1).drop()", ".nth(2).drop()", "PROTOCOLTEST itsg5_dcc_airtime: FAIL"),
    "radio-121": ("NgvPpdu", "ngvBits |= ((~dividend) & 15u) << 14;", "ngvBits |= ((~dividend) & 15u) << 14;\n                    ngvBits ^= 1u << 14;",
                  "Serialized SIGNAL fields differ"),
    "radio-130": ("OcbEdca", "256 + 32 + 13 + 49", "256 + 32 + 13 + 48", "assertion failed"),
    "radio-132": ("OcbReceiveFiltering", "if (run != 2)\n                            data.setSequenceNumber",
                  "if (run == 2) data.setRetry(true);\n                        else data.setSequenceNumber", "assertion failed"),
    "radio-142": ("GeoNetworkingIntrospection_1", "GeoNetworkingCommonHeader.trafficClass == 2 && ", "",
                  "GeoNetworking filter accepted a mismatched field"),
}


def run(key):
    name, before, after, diagnostic = CONTROLS[key]
    path, = (ROOT / "tests").rglob(name + ".test")
    source = path.read_text()
    if source.count(before) != 1:
        raise ValueError(f"{key} expected one replacement in {path}")
    with tempfile.NamedTemporaryFile(mode="w", prefix="ReviewControl", suffix=".test", dir=path.parent) as tmp:
        tmp.write(source.replace(before, after))
        tmp.flush()
        result = subprocess.run([ROOT / "tests/run-test", tmp.name], cwd=ROOT, env=dict(os.environ, MODE="release"),
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if not result.returncode or diagnostic not in result.stdout:
        raise RuntimeError(f"{key} unexpected outcome\n{result.stdout}")
    print(key, "detected", diagnostic, flush=True)


def missing_run():
    # Keep the actual simulation and its PASS checks. Supply the wrapper with
    # a truncated report after opp_test finishes to isolate its range check.
    import shutil
    with tempfile.TemporaryDirectory() as folder:
        shim = Path(folder) / "opp_test"
        shim.write_text("""#!/bin/bash
set -eu
"$REAL_OPP_TEST" "$@"
if [[ $1 == run ]]; then
    while [[ $1 != -w ]]; do shift; done
    sed -i '/^Preparing for running configuration .* run #1/,$d' "$2"/*/test.out
fi
""")
        shim.chmod(0o700)
        env = dict(os.environ, MODE="release", REAL_OPP_TEST=shutil.which("opp_test"), PATH=folder + os.pathsep + os.environ["PATH"])
        result = subprocess.run([ROOT / "tests/run-test", "tests/protocol/isotp/Iso15765SingleAndMultiFrame.test"],
                                cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if not result.returncode or "unexpected run selection or verdict count" not in result.stdout:
            raise RuntimeError(result.stdout)
        print("mixed-028 detected missing run")


if __name__ == "__main__":
    missing_run()
    for key in CONTROLS:
        run(key)
