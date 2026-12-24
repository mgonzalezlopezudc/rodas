# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the CAN recovery, FlexRay, LIN and SUMO negative controls against temporary release fixtures.

Pass individual review IDs to select a subset. Run without arguments for all.
"""

import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]

# Change the stimulus or suppress or distort one observation at the test boundary.
# The diagnostic distinguishes the intended failure from a compilation or setup error.
# Inject an extra contribution by A at the first recovery group. Leave
# every scheduled contribution by C in place.
EXTRA_ACK = (
    "const auto idle = SimTime(22, SIMTIME_US);",
    """if (recovery.occurrences == 0)
                getSimulation()->getSystemModule()->getSubmodule("bus")->emit(registerSignal("canAckContributor"), 0L);
            const auto idle = SimTime(22, SIMTIME_US);""",
    "signal=canAckContributor",
)

CONTROLS = {
    "can-036": EXTRA_ACK,
    "can-148": EXTRA_ACK,
    "can-149": (
        "222 * recovery.peerAcks", "222 * (recovery.peerAcks == 1 ? 0 : recovery.peerAcks)",
        "Recovery notification 3 reported 1 groups at 0.007274, expected one at 0.007074"),
    "flexray-022": (
        "inject(42, 10, Kind::ACCEPTED);\n            inject(42, 10, Kind::EQUAL_SEQUENCE_SUPPRESSED);",
        "inject(42, 10, Kind::EQUAL_SEQUENCE_SUPPRESSED);\n            inject(42, 10, Kind::ACCEPTED);",
        "Unexpected decision for stream 2 sequence 42"),
    "sumo-005": (
        'status(monitor)', 'status("Ethernet monitor   payload verified awaiting observation")',
        "Monitor and actuator must remain independent"),
    "flexray-136": (
        'c.event.time >= SimTime(10098000', 'SimTime(10104400, SIMTIME_NS) >= SimTime(10098000',
        "assertion failed"),
    "flexray-167": (
        'c.event.time >= SimTime(57220000', 'SimTime(57226525, SIMTIME_NS) >= SimTime(57220000',
        "assertion failed"),
    "flexray-038": (
        'std::istringstream rows(text);',
        'text.insert(text.find(start), "1"); std::istringstream rows(text);',
        "Unexpected controlled wire row"),
    "flexray-182": (
        'return shortenedTxId;', 'return shortenedTxId + 1;',
        "Shortened transmission tree differs from injected ID"),
    "mixed-060": (
        'run == 2 ? 1 : 0', 'run != 0 ? 1 : 0', "linInvalidResponse"),
}


def run(key, path):
    old, new, diagnostic = CONTROLS[key]
    source = path.read_text()
    if key.startswith("can-"):
        source = source.replace('#include "../../CanRecoveryObserver.h"', (path.parent / "CanRecoveryObserver.h").read_text())
    if source.count(old) != 1:
        raise ValueError(f"{key} requires exactly one match in {path}")
    with tempfile.NamedTemporaryFile(mode="w", prefix="ReviewControl", suffix=".test", dir=path.parent) as tmp:
        # opp_test derives the NED namespace from the temporary filename.
        # Match it in the explicit C++ namespace of the SUMO probes.
        if key.startswith("sumo-"):
            source = source.replace(f"namespace {path.stem}", f"namespace {Path(tmp.name).stem}")
        tmp.write(source.replace(old, new))
        tmp.flush()
        result = subprocess.run([ROOT / "tests/run-test", tmp.name], cwd=ROOT, env=dict(os.environ, MODE="release"),
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode == 0 or diagnostic not in result.stdout:
        raise RuntimeError(f"Unexpected result for {key}\n{result.stdout}")
    print(f"{key} release matched {diagnostic}", flush=True)


if __name__ == "__main__":
    with (ROOT / "audit/automotive-seventh-review/assessments.csv").open() as stream:
        paths = {row["id"]: ROOT / row["file"] for row in csv.DictReader(stream)}
    for finding in sys.argv[1:] or CONTROLS:
        run(finding, paths[finding])
