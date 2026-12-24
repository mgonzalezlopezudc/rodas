# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the fifth review controls in temporary copies of three tests."""
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]


def probe(path, source, mode, label, failure=None):
    if source == path.read_text():
        raise ValueError(f"{label} did not modify the input")
    with tempfile.NamedTemporaryFile(mode="w", prefix="ReviewControl", suffix=".test", dir=path.parent) as test:
        test.write(source)
        test.flush()
        result = subprocess.run([ROOT / "tests/run-test", test.name], cwd=ROOT, env=dict(os.environ, MODE=mode),
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    expected = failure or "Aggregate result: PASS"
    if (result.returncode != 0) != bool(failure) or expected not in result.stdout:
        raise RuntimeError(f"Unexpected result for {label}\n{result.stdout}")
    print(f"{label} ({mode}) matched {expected}", flush=True)


def can_length():
    path = ROOT / "tests/protocol/can/Iso11898CanFdDlcAndEsi.test"
    source = path.read_text()
    guard = '''        .meanwhile(never(on("ecuB.can[0].mac").signal("packetSentToLower").filterEvent([](const MatchContext& c) {
            return c.event.packet->peekAtFront<CanFrameHeader>()->getPayloadLength() == 12;
        }).within(0.01)))
'''
    guarded = source.replace("        // CBFF", guard + "        // CBFF")

    def send_twelve(text):
        return text.replace("payloadLength = 24B", "payloadLength = 12B").replace(
            "getPayloadLength() == 24 && h->getDlc() == 12", "getPayloadLength() == 12 && h->getDlc() == 9")

    probe(path, guarded, "debug", "Forbid 12 bytes with original inputs")
    probe(path, send_twelve(guarded), "debug", "Forbid injected 12 bytes", "forbidden event occurred at t=0.001226")
    probe(path, send_twelve(source), "debug", "Require DLC 9 for 12 bytes")


def geographic_angle():
    path = ROOT / "tests/unit/GeoNetworkingIntrospection_1.test"
    changed = path.read_text().replace("gbc->getAngle() == 45", "gbc->getAngle() == 46")
    probe(path, changed, "debug", "Expect the wrong angle", "gbc->getAngle() == 46' does not hold")
    probe(path, changed, "release", "Expect the wrong angle")


def duplicate_notification():
    path = ROOT / "tests/protocol/flexray/FlexRayBufferOutcomes.test"
    source = path.read_text()
    # Repeat only the first notification on the observed PHY. No second bus frame is sent.
    listener = '''    struct Duplicate : public cListener {
        bool copied = false;
        void receiveSignal(cComponent *source, simsignal_t id, cObject *obj, cObject *details) override {
            if (!copied) {
                copied = true;
                source->emit(id, obj, details);
            }
        }
    };
    auto duplicate = std::make_shared<Duplicate>();
'''
    subscribe = '''        .act(action().at(0).run<cModule>("node[1].flexray.phyA", [duplicate](cModule& phy) {
            phy.subscribe("packetReceivedFromLower", duplicate.get());
        }))
'''
    guard = '''        .meanwhile(exactlyTimes(2, on("node[1].flexray.phyA").signal("packetReceivedFromLower").within(80e-6)))
'''
    for anchor, snippet in [('    return ProtocolTest(', listener), ('        .act(action().at(0)', subscribe),
                            ('        .meanwhile(exactlyTimes(1, on("node[1].flexray.phyA")', guard)]:
        pos = source.index(anchor)
        source = source[:pos] + snippet + source[pos:]
    probe(path, source, "debug", "Count two notifications alongside the existing assertion")
    single = source.replace(guard, guard.replace("exactlyTimes(2", "exactlyTimes(1"))
    probe(path, single, "debug", "Count one notification without an assertion", "allows at most 1 occurrences, and saw 2")


if __name__ == "__main__":
    can_length()
    geographic_angle()
    duplicate_notification()
