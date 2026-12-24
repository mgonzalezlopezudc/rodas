# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the selected radio mutations in temporary release fixtures."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]

# Only run the case under challenge. Each replacement must hit once and
# the changed test must fail with its intended runtime diagnostic.
CONTROLS = {
    "radio-N05-first": ("ItsG5Profile2Formats", 5, "dataStarts.push_back(tx->getStartTime());",
                        "if (run != 5) dataStarts.push_back(tx->getStartTime());", "Expected 4 data starts, recorded 0"),
    "radio-N05-second": ("ItsG5Profile2Formats", 6, "dataStarts.push_back(tx->getStartTime());",
                         "if (dataStarts.empty()) dataStarts.push_back(tx->getStartTime());", "Expected 4 data starts, recorded 1"),
    "radio-009": ("CamCongestionFeedback", 0,
                  '"globalChannelBusyRatio", noRatio', '"globalChannelBusyRatio", 0.81',
                  "PROTOCOLTEST cam_congestion_feedback: FAIL"),
    "radio-010": ("CamDissemination", 7,
                  "(service.*generateFromSample)(sample);",
                  "auto now = sample; now.timestamp = 64500 + simTime().inUnit(SIMTIME_MS); (service.*generateFromSample)(now);",
                  "signal=camReceived"),
    "radio-018": ("CamDissemination", 2,
                  "computeGeographicCoordinate(Coord(5, 0, 0))", "computeGeographicCoordinate(Coord(6, 0, 0))",
                  "signal=camReceived"),
    "radio-031": ("DenmDissemination", 10,
                  "e.area.angle = 90;", "e.area.angle = 90; ++e.area.longitude;", "assertion failed"),
    "radio-035": ("DenmDissemination", 1,
                  "SimTime(run == 1 ? 0.10 : 0));",
                  """SimTime(run == 1 ? 0.10 : 0));
            Packet duplicate("extraCancellation", makeShared<BytesChunk>(*cancellationBytes));
            service.emit(cComponent::registerSignal("denmSubmitted"), &duplicate);""",
                  "allows at most 6"),
    "radio-111": ("ItsG5Profile2Congestion", 1,
                  "const auto hold = SimTime(3744,", "const auto hold = SimTime(3840,",
                  "Unexpected follow-up eligibility"),
    "radio-N01": ("NgvPpdu", 0, "header->getCrc() ^ 1", "header->getCrc()",
                  "signal=packetSentToUpper"),
    "radio-N02": ("NgvPpdu", 3, "736, false, 467, 44", "736, false, 472, 4",
                  "Unexpected NGV PSDU length or PHY padding"),
    "radio-N04": ("OcbEdca", 0,
                  ".assertEvent(atAckTimeout)\n        .describe(\"the first frame",
                  """.assertEvent([](const MatchContext& c) {
            return c.event.time.raw() - c.get("attemptTime").intValue() == SimTime(289, SIMTIME_US).raw();
        })
        .describe("the first frame""",
                  "signal=retryLimitReached"),
}


def run(key):
    fixture, number, before, after, diagnostic = CONTROLS[key]
    path, = (ROOT / "tests/protocol").rglob(fixture + ".test")
    source = path.read_text()
    if source.count(before) != 1:
        raise ValueError(f"{key} expected one replacement in {path}")
    with tempfile.NamedTemporaryFile(mode="w", prefix="RadioControl", suffix=".test", dir=path.parent) as tmp:
        tmp.write(source.replace(before, after))
        tmp.flush()
        result = subprocess.run([ROOT / "tests/run-test", "--runs", str(number), tmp.name],
                                cwd=ROOT, env=dict(os.environ, MODE="release"), text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if (not result.returncode or diagnostic not in result.stdout or
            (diagnostic.startswith("signal=") and "assertion failed" not in result.stdout)):
        raise RuntimeError(f"{key} unexpected outcome\n{result.stdout}")
    print(key, "detected", diagnostic, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*")
    for key in parser.parse_args().ids or CONTROLS:
        run(key)
