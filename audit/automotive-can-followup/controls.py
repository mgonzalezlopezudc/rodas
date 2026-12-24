# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run disposable CAN fixture mutations from the RODAS root in both modes."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runpy import run_path

probe = run_path("audit/automotive-eleventh-review/native_controls.py")["probe"]


def control(key, link, role, change, diagnostic):
    # Intervene on the real bus indication, after the wire-image checks.
    code = f"""
class CounterControl : public CanObservedPhy
{{
    void handleMessage(omnetpp::cMessage *msg) override {{
        using namespace inet::physicallayer;
        auto *sig = dynamic_cast<CanSignal *>(msg);
        auto node = getParentModule()->getParentModule();
        if (sig && msg->arrivedOn("phys$i") && node->isName("{role}") && node->getParentModule()->isName("{link}")) {{
            {change}
        }}
        CanObservedPhy::handleMessage(msg);
    }}
}};
Define_Module(CounterControl);
"""
    old = "Define_ProtocolTestProgram()"
    new = code + old
    # Include the target's INI assignment in the same contiguous substitution.
    fixture = Path("tests/protocol/can/Iso11898CounterPolarity.test").read_text()
    end = '*.*.*.can[0].phy.typename = "CanObservedPhy"'
    block = fixture[fixture.index(old) : fixture.index(end) + len(end)]
    replacement = (
        block.replace(old, new)
        .replace(
            "simple CounterBus extends",
            "simple CounterControl extends CanObservedPhy { @class(CounterControl); }\nsimple CounterBus extends",
        )
        .replace(end, '*.*.*.can[0].phy.typename = "CounterControl"')
    )
    return key, "Iso11898CounterPolarity", 0, block, replacement, diagnostic


cases = [
    control(
        "reverse-exempt",
        "dominant",
        "sender",
        "sig->setRecessiveStuffOverridden(true);",
        "dominant.sender.can[0].mac signal=canTecChanged",
    ),
    control(
        "no-exemption",
        "recessive",
        "sender",
        "sig->setRecessiveStuffOverridden(false);",
        "recessive.sender.can[0].mac signal=canTecChanged",
    ),
    control(
        "no-post-flag",
        "longFlag",
        "receiver",
        "if (sig->getSignalType() == CAN_SIG_DOMINANT_AFTER_FLAG) { delete msg; return; }",
        "longFlag.receiver.can[0].mac signal=canRecChanged",
    ),
]

cases += [
    (key, "Iso11898ControllerDecisions", 1, old, new, diagnostic)
    for key, old, new, diagnostic in [
        (
            "phantom-detector",
            "CanPhaseObserver::handleMessage(msg);",
            """if (msg == errorAbortTimer && pendingErrorDetectorPorts.empty())
            emit(registerSignal("scheduledDetector"), 1L);
        CanPhaseObserver::handleMessage(msg);""",
            "echo.bus signal=scheduledDetector",
        ),
        (
            "spurious-error",
            'emit(registerSignal("matchedBids"), long(a->getCanId()));',
            """{
                    emit(registerSignal("matchedBids"), long(a->getCanId()));
                    getModuleByPath("^.b.can[0].phy")->emit(registerSignal("observedDetectorErrorType"), -long(CAN_ERR_BIT));
                }""",
            "matched.b.can[0].phy signal=observedDetectorErrorType",
        ),
        (
            "corrupt-confirmation",
            "c.event.value == *tree",
            "c.event.value == *tree + 1",
            "matched.a.can[0].mac signal=canTransmissionConfirmed",
        ),
    ]
]
cases += [
    (key, "Iso11898XlBerSweep", 0, old, new, diagnostic)
    for key, old, new, diagnostic in [
        (
            "can-101-fixed",
            "dataBitErrorRate = rate;",
            "dataBitErrorRate = rate == 2e-5 ? 0 : rate;",
            "XL BER marginal mismatch",
        ),
        (
            "can-101-stratum",
            "dataBitErrorRate = rate;",
            "dataBitErrorRate = rate > 2e-5 && rate < 4e-5 ? 0 : rate;",
            "XL BER marginal mismatch",
        ),
        (
            "can-101-adjacent",
            "faults += hit;",
            "if (i % 2 == 1) hit = previous > 0;\n            faults += hit;",
            "XL BER adjacent decisions",
        ),
    ]
]
cases += [
    (
        "fixed-sample",
        "Iso11898CounterPolarity",
        0,
        "earlySample.receiver.can[0].phy.enableBitTimingCheck = true",
        "earlySample.receiver.can[0].phy.enableBitTimingCheck = false",
        "earlySample.receiver.can[0].mac signal=canRecChanged",
    ),
    (
        "xl-short-flag",
        "Iso11898MalformedFrameAck",
        0,
        "errorDominantEndTime - errorFlagStartTime",
        "errorDominantEndTime - errorFlagStartTime - SimTime(2, SIMTIME_US)",
        "bus signal=dominantInterval",
    ),
    (
        "xl-wrong-tree",
        "Iso11898MalformedFrameAck",
        0,
        "c.event.value == bidTrees.at(id)",
        "c.event.value == bidTrees.at(id) + (id == 0)",
        "sender.can[0].mac signal=canTransmissionConfirmed",
    ),
    (
        "extra-ack",
        "Iso11898FaultInjection",
        0,
        "if (msg == errorEndTimer)",
        'if (msg == errorEndTimer && getParentModule()->isName("badCrc")) emit(registerSignal("canAckSample"), 0L);\n        if (msg == errorEndTimer)',
        "badCrc.bus signal=canAckSample",
    ),
    (
        "short-flag",
        "Iso11898FaultInjection",
        0,
        "errorDominantEndTime - errorFlagStartTime",
        "errorDominantEndTime - errorFlagStartTime - SimTime(2, SIMTIME_US)",
        "badCrc.bus signal=dominantInterval",
    ),
    (
        "fd-early",
        "Iso11898FaultInjection",
        0,
        "fd ? 1122000 : 1202000",
        "fd ? 1120000 : 1202000",
        "badFdCrc.sender.can[0].phy signal=observedTxError",
    ),
    (
        "xl-missing-sample",
        "Iso11898MalformedFrameAck",
        0,
        "attempts[0] == 1 && c.event.time == SimTime(5062900",
        "attempts[0] == 2 && c.event.time == SimTime(5062900",
        "bus signal=canAckSample",
    ),
]

if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        for output in pool.map(
            probe, [(*case, mode) for mode in ("release", "debug") for case in cases]
        ):
            print(output, flush=True)
