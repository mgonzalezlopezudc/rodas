# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run temporary release fixtures for selected finding IDs (default all).

Each control requires a failed run and a specific diagnostic. mixed-N01
reproduces a model limitation, so its diagnostic is evidence of missing support.
"""

from concurrent.futures import ThreadPoolExecutor
import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]

CONTROLS = {
    "sumo-039": (
        'snapshot.time != time || changes.size()',
        'snapshot.time != time || changes.size() - 1',
        'SUMO published before committing tick 1'),
    "sumo-040": (
        '~MobilitySession() override { close(); }',
        '~MobilitySession() override {}',
        'Rejected SUMO step left the test session open'),
    "sumo-041": (
        'requirePose(first, Coord(20, 10, 0), Coord::X_AXIS, 5, -2);',
        'requirePose(first, Coord(20, 10, 0), Coord::X_AXIS, 0, -2);',
        'Unexpected SUMO pose of first'),
    "can-101": (
        '*.ber[0].sender.can[0].phy.dataBitErrorRate = 3e-5',
        '*.ber[0].sender.can[0].phy.dataBitErrorRate = 0',
        'BER trial 0: 160 attempts, 0 injections, 160 delivered'),
    "flexray-054": (
        '.act(action().at(724e-6)',
        '''.act(action().at(710e-6).run<cModule>("star", [](cModule& star) {
            star.emit(cComponent::registerSignal("starWakeupDetected"), 2L);
        }))
        .act(action().at(724e-6)''',
        'allows at most 1 occurrences, and saw 2'),
    "flexray-056": (
        'FlexRayTestSupport::isPayload(c, 86, 0, 1, {3, 4}, 1);\n            }));',
        '''FlexRayTestSupport::isPayload(c, 86, 0, 1, {3, 4}, 1);
            }))
        .act(action().at(0.0085).run<FlexRayTestHost>("node[2].host", [](FlexRayTestHost& host) {
            Packet extra("late delivery");
            host.emit(packetReceivedFromLowerSignal, &extra);
        }));''',
        'allows at most 1 occurrences, and saw 2'),
    # Insert another delivery after the legitimate cycle 1 packet.
    "flexray-062": (
        '.act(action().at(0.00512)',
        '''.act(action().at(0.00511).run<FlexRayTestHost>("node[1].host", [](FlexRayTestHost& host) {
            Packet extra("late delivery");
            host.emit(packetReceivedFromLowerSignal, &extra);
        }))
        .act(action().at(0.00512)''',
        'allows at most 1 occurrences, and saw 2'),
    # Preserve both odd deviations, but mislabel ID 1 as ID 2.
    "flexray-127": (
        'measurements.emplace_back(identity->frameId,',
        'measurements.emplace_back(identity->cycle == 1 ? 2 : identity->frameId,',
        'Expected A measurements for IDs 1 and 2 with zero deviation in cycle 1'),
    "flexray-152": (
        'if (signal == cComponent::registerSignal("syncMeasured"))',
        '''if (identity->channel == 1)
                return;
            if (signal == cComponent::registerSignal("syncMeasured"))''',
        'Expected measured and eligible ID 1 on A and B in cycles 2 and 3'),
    # Emit a response at the provider boundary only. The client must still time out.
    "mixed-070": (
        '// A Find is allowed while unavailable.',
        '''if (run == 1 && bytes.size() == 20 && bytes[11] == 1) {
                bytes[14] = 0x81;
                Packet response("discarded reply");
                response.insertAtBack(makeShared<BytesChunk>(bytes));
                provider->emit(signal, &response);
            }
            // A Find is allowed while unavailable.''',
        'Unexpected provider RPC response count 1'),
    "mixed-N01": (
        'discoveryAddress = "server"', 'discoveryAddress = "239.255.0.1"',
        'SOME/IP discovery requires an IPv4 unicast peer'),
    # Keep the factor, but lose attribution to the truck.
    "sumo-090": (
        'penetrations.emplace_back(event->object, event->loss);',
        'penetrations.emplace_back(nullptr, event->loss);',
        'Expected the truck body alone to account for the link loss'),
    "sumo-091": (
        'object->getPosition().distance(Coord(-11.8', 'Coord(NAN, 0, 1.5).distance(Coord(-11.8',
        'Configured body position is incorrect'),
}


def run(key, path):
    old, new, diagnostic = CONTROLS[key]
    source = path.read_text()
    if source.count(old) != 1:
        raise ValueError(f"{key} requires exactly one match in {path}")
    with tempfile.NamedTemporaryFile(mode="w", prefix="ReviewControl", suffix=".test", dir=path.parent) as tmp:
        # Match the generated NED namespace for explicit C++ probes.
        if key.startswith("sumo-"):
            source = source.replace(f"namespace {path.stem}", f"namespace {Path(tmp.name).stem}")
        if key == "mixed-070":
            source = source.replace('#include "ProtocolTest.h"',
                                    '#include "ProtocolTest.h"\n#include "inet/common/packet/chunk/BytesChunk.h"')
        tmp.write(source.replace(old, new))
        tmp.flush()
        result = subprocess.run([ROOT / "tests/run-test", tmp.name], cwd=ROOT, env=dict(os.environ, MODE="release"),
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode == 0 or diagnostic not in result.stdout:
        raise RuntimeError(f"Unexpected result for {key}\n{result.stdout}")
    print(f"{key} release matched {diagnostic}", flush=True)


if __name__ == "__main__":
    with (ROOT / "audit/automotive-eighth-review/assessments.csv").open() as stream:
        paths = {row["id"]: ROOT / row["file"] for row in csv.DictReader(stream)}
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(run, key, paths[key]) for key in sys.argv[1:] or CONTROLS]
        for job in jobs:
            job.result()
