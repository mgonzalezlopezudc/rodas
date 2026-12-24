# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the sixth review controls in temporary copies of the corrected fixtures."""
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]


def probe(path, source, mode, label, failure):
    if source == path.read_text():
        raise ValueError(f"{label} did not modify the input")
    with tempfile.NamedTemporaryFile(mode="w", prefix="ReviewControl", suffix=".test", dir=path.parent) as test:
        test.write(source)
        test.flush()
        result = subprocess.run([ROOT / "tests/run-test", test.name], cwd=ROOT, env=dict(os.environ, MODE=mode),
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    expected = failure
    if result.returncode == 0 or expected not in result.stdout:
        raise RuntimeError(f"Unexpected result for {label}\n{result.stdout}")
    print(f"{label} ({mode}) matched {expected}", flush=True)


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
    for anchor, snippet in [('    return ProtocolTest(', listener), ('        .act(action().at(0)', subscribe)]:
        pos = source.index(anchor)
        source = source[:pos] + snippet + source[pos:]
    probe(path, source, "debug", "Duplicate PHY notification", "allows at most 1 occurrences, and saw 2")


def change(filename, old, new, diagnostic, mode="release"):
    path = ROOT / "tests" / filename
    source = path.read_text()
    if source.count(old) != 1:
        raise ValueError(f"Expected one occurrence of {old} in {path}")
    probe(path, source.replace(old, new), mode, filename, diagnostic)


if __name__ == "__main__":
    duplicate_notification()
    change("unit/GeoNetworkingIntrospection_1.test", "gbc->getAngle() == 45", "gbc->getAngle() == 46",
           "Incorrect GBC dimensions")
    change("unit/BrakeCommand_1.test", "0xe8, 0x2d", "0xe8, 0x2e", "Brake command failed enable bytes")
    change("protocol/can/Iso11898CanFdDlcAndEsi.test", "h->getDlc() == 9", "h->getDlc() == 10",
           "PROTOCOLTEST iso11898_can_fd_dlc_and_arb: FAIL")
    change("protocol/isotp/Iso15765SingleAndMultiFrame.test", "data[i] = static_cast<uint8_t>(i)",
           "data[i] = static_cast<uint8_t>(i == 13 ? 20 : i == 20 ? 13 : i)",
           "PROTOCOLTEST iso15765_single_and_multi_frame: FAIL")
    change("protocol/isotp/Iso15765FlowControlAndTimers.test", "9.9ms,9.9ms,10.5ms", "9.9ms,9.9ms,9.9ms",
           "PROTOCOLTEST iso15765_flow_control_and_timers: FAIL")
    change("protocol/can/Iso11898FaultInjection.test", "!shortFrames.erase(c.event.treeId)",
           "!shortFrames.erase(-1)", "forbidden event occurred at t=0.010094")
