# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the FlexRay and SUMO negative controls against temporary release fixtures.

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
CONTROLS = {
    "flexray-001": (
        "if (selection.eligible != accSeqs)",
        """auto lost = accSeqs.begin()->first.first;
        for (const auto& channel : {"A", "B"}) {
            accSeqs.erase({lost, channel});
            rcvSeqs.erase({lost, channel});
        }
        if (selection.eligible != accSeqs)""",
        "Expected every selected pair after integration"),
    "flexray-014": (
        "->shortenPulse(activeId);", "->getId();",
        "Expected a single shortened transmission at the link"),
    "flexray-021": (
        "t='101ms'", "t='106ms'",
        "Expected only A for sequence 20"),
    "flexray-029": (
        "if (disp1->writes.size() != 3)", "disp1->writes.pop_back(); if (disp1->writes.size() != 3)",
        "Expected three releases of dynamic slot 87"),
    "flexray-042": (
        "false, false, false, 2);", "false, false, false, 1);",
        "Unexpected combined level during wakeup collision qualification"),
    "flexray-044": (
        "if (host.rejections !=", "host.rejections.clear(); if (host.rejections !=",
        "Expected coding rejection of each overlapping contribution"),
    "flexray-069": (
        "if (h.receivedStarts[0] != std::vector<simtime_t>{SimTime(3500125",
        "h.updateIds[0].clear(); if (h.receivedStarts[0] != std::vector<simtime_t>{SimTime(3500125",
        "Admitted frame before disable must forward both start and shortening update"),
    "flexray-070": (
        "if (h.receivedStarts[0] != std::vector<simtime_t>{SimTime(3740125",
        "h.receivedStarts[0].clear(); if (h.receivedStarts[0] != std::vector<simtime_t>{SimTime(3740125",
        "Only the fresh frame after restoration may reach the receiver"),
    "flexray-077": (
        "if (event->version == 2", "event->previousValidVersion.reset(); if (event->version == 2",
        "Slot 303 must be accepted and remain pending"),
    "flexray-163": (
        "1, 3, 1, true, true, true, false, false, false, -1, false, 8",
        "1, 3, 1, true, true, true, false, false, false, 90, false, 8",
        "on node[1].flexray.phyB signal=packetReceivedFromLower"),
    "flexray-171": (
        "return e.time.raw();", "return e.time.raw() + 1;",
        "on node[0].flexray.controller signal=wakeupResult"),
    "sumo-026": (
        "common->getMaximumHopLimit() != 1", "common->getMaximumHopLimit() + 1 != 1",
        "Expected one single-hop transmission from the CAM generator"),
    "sumo-027": (
        "area->getAngle() != 0", "area->getAngle() + 1 != 0",
        "Unexpected DENM destination circle"),
    "sumo-028": (
        "const auto& indication = packet->getTag<GeoNetworkingInd>();",
        """packet->getTagForUpdate<GeoNetworkingInd>()->setGeoBroadcast(false);
            const auto& indication = packet->getTag<GeoNetworkingInd>();""",
        "Mislabeled or misdirected roadside payload"),
    "sumo-034": (
        "if (observation.phase != (id == \"west\" ? 6 : 3) || simTime()",
        """if (simTime() >= SimTime(0.535)) observation.phase = -1;
                if (observation.phase != (id == "west" ? 6 : 3) || simTime()""",
        "Scripted phase or publication changed before expiry"),
    "sumo-042": (
        "{90, 0, 270, 180}", "{90, 0, 90, 180}",
        "Incorrect paired mobility pose at tick 3"),
    "sumo-045": (
        "int tick = changes / 2 + 1;", "if (simTime() == 0.2) return; int tick = changes / 2 + 1;",
        "Unexpected pedestrian or vehicle callback at tick 2"),
}


def run(key, path):
    old, new, diagnostic = CONTROLS[key]
    source = path.read_text()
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
    with (ROOT / "audit/automotive-sixth-review/assessments.csv").open() as stream:
        paths = {row["id"]: ROOT / row["file"] for row in csv.DictReader(stream)}
    for finding in sys.argv[1:] or CONTROLS:
        run(finding, paths[finding])
