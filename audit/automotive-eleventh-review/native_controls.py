# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run each negative control on a disposable fixture, requiring its own diagnostic."""

import argparse
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Preserve PHY diagnostics while bypassing a selected local decision.
oldcmp = "return CanPhy::compareBit(index, driven, sampled, signal);"
newcmp = (
    "bool result = CanPhy::compareBit(index, driven, sampled, signal);\n        return "
)
oldflag = 'return request && !change("withhold");'
cases = [
    (
        "can-016",
        oldcmp,
        newcmp + '(change("withdraw") && index == 1) ? false : result;',
        "arbitration.",
    ),
    (
        "can-026-echo",
        oldcmp,
        newcmp
        + '(change("echo") && signal == registerSignal("canCollisionSample")) || result;',
        "echo.",
    ),
    (
        "can-026-drive",
        oldflag,
        'return request && (!change("withhold") || error == CAN_ERR_BIT);',
        "collision.",
    ),
    (
        "can-034-delay",
        "return CanPhy::propagationLimitExceeded(roundTrip, transmitterRate);",
        'return CanPhy::propagationLimitExceeded(roundTrip, transmitterRate) || change("delay");',
        "delay.",
    ),
    (
        "can-034-rate",
        "return CanPhy::dataRateMismatch(xl, transmitterRate);",
        'return CanPhy::dataRateMismatch(xl, transmitterRate) || change("rate");',
        "rate.",
    ),
    (
        "can-108",
        "return CanPhy::detectPcrcError(header, local);",
        'return CanPhy::detectPcrcError(header, local) || change("repair");',
        "pcrc.b.",
    ),
    (
        "can-129",
        oldflag,
        'return request && (!change("withhold") || error == CAN_ERR_STUFF);',
        "slip.",
    ),
]
outcomes = [
    (
        "can-066",
        "CoWinnerAckTiming",
        'emit(registerSignal("observedActiveFlag"),',
        """if (sig->getSignalType() == CAN_SIG_ACK_ERROR && simTime() == SimTime(7065600, SIMTIME_NS))
                    getParentModule()->getSubmodule("mac")->emit(registerSignal("canTransmissionConfirmed"), 42L);
                emit(registerSignal("observedActiveFlag"),""",
        "signal=canTransmissionConfirmed",
    ),
    (
        "can-NV01",
        "SuspendAndExceptions",
        "CanObservedPhy::handleMessage(msg);",
        """if (signal && signal->getSignalType() == CAN_SIG_DATA_FRAME && simTime() == SimTime(20676, SIMTIME_US) &&
            getParentModule()->getParentModule()->isName("ecuA")) {
            delete msg;
            return;
        }
        CanObservedPhy::handleMessage(msg);""",
        "signal=packetReceivedFromLower",
    ),
    (
        "can-NV02",
        "MalformedFrameAck",
        "bit = fcp + 3;",
        """bit = fcp + 3;
                    emit(registerSignal("canAckPulseScheduled"), 1L);""",
        "signal=canAckPulseScheduled",
    ),
    (
        "can-101",
        "XlBerSweep",
        "7.3e-5,7.3e-5,1.91e-4,1.91e-4",
        "3e-5,3e-5,1e-4,1e-4",
        "XL BER decision mismatch",
    ),
    (
        "can-054",
        "CanXlPriorityAndVcid",
        "0x11220000/0xFFFF0000",
        "0x11223344/0xFFFFFFFF",
        "signal=packetSentToUpper",
    ),
    (
        "can-NF02",
        "XlBerSweep",
        "8 * length + 32",
        "8 * (length + 255 - 2 * ((length - 1) % 256)) + 32",
        "XL BER decision mismatch",
    ),
]
controls = [
    (
        "missing-cap",
        "SumoItsG5Intersection",
        4,
        "observation.adviceOutstanding = true;",
        "observation.adviceOutstanding = simTime() >= SimTime(0.6);",
        "Expected active south advice before expiry",
    ),
    (
        "expiry-nan",
        "SumoItsG5Intersection",
        4,
        "if (!std::isfinite(value) ||",
        "if (simTime() == SimTime(0.6)) value = NAN;\n        if (!std::isfinite(value) ||",
        "Expected a positive speed cap or -1 for release",
    ),
    (
        "can-NW81",
        "Iso11898Arbitration",
        0,
        "CanPhaseObserver::handleMessage(msg);",
        """CanPhaseObserver::handleMessage(msg);
        if (simTime() > SimTime(8026, SIMTIME_US))
            getModuleByPath("^.ecuC.can[0].phy")->emit(registerSignal("canArbitrationSample"), 56L);""",
        "allows at most 21 occurrences",
    ),
    (
        "sumo-034",
        "SumoItsG5Intersection",
        1,
        "observation.usableBeforeReplay = true;",
        "observation.usableBeforeReplay = false;",
        "Missing retained observations",
    ),
    (
        "sumo-035",
        "SumoItsG5Intersection",
        3,
        "slowed = true;",
        "slowed = false;",
        "Missing or incorrect live advice",
    ),
    (
        "sumo-036",
        "SumoItsG5Intersection",
        4,
        "observation.releasedOnExpiry = true;",
        "observation.releasedOnExpiry = false;",
        "Expected scripted advice release",
    ),
    (
        "sumo-046",
        "SumoPedestrianMobility",
        1,
        "checkMobility(vehicle, car.position, car.speed, car.acceleration);",
        "checkMobility(vehicle, car.position, car.speed + (simTime() == SimTime(200, SIMTIME_MS)), car.acceleration);",
        "Mobility does not match the expected state at tick 1",
    ),
    (
        "sumo-059",
        "SumoSignalAdvisory",
        3,
        "++packetsProcessed;",
        "",
        "processed 0 packets and 8 steps",
    ),
    (
        "sumo-064",
        "SumoSpeedControl",
        10,
        'expectError([&] { mobility->requestSpeed(std::numeric_limits<double>::infinity()); }, "finite");',
        "",
        "Expected five rejected speed requests",
    ),
    (
        "can-NW07",
        "Iso11898CanXlPriorityAndVcid",
        0,
        "0x11220000/0xFFFF0000",
        "0x11000000/0xFF000000",
        "signal=packetSentToUpper",
    ),
    (
        "can-NW04",
        "Iso11898BitTimingModel",
        1,
        "state->port = int(c.event.value) / 2;",
        "state->port = 1;",
        "needs at least 230 occurrences, and saw 116",
    ),
    (
        "can-NW03",
        "CanBitTiming_1",
        0,
        "CAN_CHECK(exact.stuffBitsData == dataStuff);",
        "++exact.stuffBitsData; ++exact.dataBits; CAN_CHECK(exact.stuffBitsData == dataStuff);",
        "exact.stuffBitsData == dataStuff",
    ),
    (
        "sumo-031",
        "SumoItsG5Intersection",
        2,
        'duration="3603"',
        'duration="3700"',
        "Missing hour boundary",
    ),
]
for name, stamp in [("ActionPoint", "0.01505"), ("SingleShot", "0.01005")]:
    target = '.once(on("node[1].flexray.phyA").signal("packetReceivedFromLower").within(0.005'
    controls.append(
        (
            name + "Delivery",
            "FlexRayStatic" + name,
            0,
            target,
            ".act(action().at("
            + stamp
            + ').run<FlexRayTestHost>("node[1].host", [](FlexRayTestHost& host) { Packet p("duplicate"); host.emit(cComponent::registerSignal("packetReceivedFromLower"), &p); }))\n        '
            + target,
            "allows at most",
        )
    )
for name, corruption in [
    ("ActionPoint", "bytes[5] = 0x33;"),
    ("NullFrame", "bytes[0] |= 0x40;"),
]:
    controls.append(
        (
            name + "Null",
            "FlexRayStatic" + name,
            0,
            "return bytes.size() == 24",
            corruption + " return bytes.size() == 24",
            "assertion failed",
        )
    )
for rn, session in [(1, 2), (3, 3)]:
    controls.append(
        (
            "Session" + str(session),
            "SomeIpDiscovery",
            rn,
            "request[11] = session;",
            f"request[11] = session == {session} ? 1 : session;",
            "signal=packetSent",
        )
    )
    controls.append(
        (
            "Port" + str(session),
            "SomeIpDiscovery",
            rn,
            "getDestPort() == servicePort &&",
            "getDestPort() == (session == "
            + str(session)
            + " ? 30512 : servicePort) &&",
            "signal=packetReceived",
        )
    )
    controls.append(
        (
            "Timer" + str(session),
            "SomeIpDiscovery",
            rn,
            "+ SimTime(50, SIMTIME_MS);",
            "+ SimTime(c.event.value == " + str(session) + " ? 49 : 50, SIMTIME_MS);",
            "signal=rpcTimeout",
        )
    )
controls.append(
    (
        "Find",
        "SomeIpDiscovery",
        1,
        "serviceAvailable = available;",
        """serviceAvailable = available;
        if (available) {
            Packet p("spurious Find", makeShared<BytesChunk>(initialFind));
            getModuleByPath("^.client.app[0]")->emit(registerSignal("packetSent"), &p);
        }""",
        "Directed Find while service is available",
    )
)
for name, module in [
    ("retryLimitReached", '(edcafPath + ".recoveryProcedure").c_str()'),
    ("packetDropped", '"sender.wlan.mac.hcf"'),
]:
    controls.append(
        (
            name,
            "OcbEdca",
            0,
            "return edcaf->isOwning()",
            """if (!retry && id == 1) {
            auto module = edcaf->getSimulation()->getSystemModule()->getModuleByPath("""
            + module
            + ''');
            auto p = c.event.packet->dup();
            PacketDropDetails details; details.setReason(RETRY_LIMIT_REACHED);
            module->emit(cComponent::registerSignal("'''
            + name
            + """"), p, &details);
            delete p;
        }
        return edcaf->isOwning()""",
            "allows at most 1",
        )
    )
controls.append(
    (
        "identity",
        "OcbEdca",
        0,
        "return atAckTimeout(c) && h->getSequenceNumber().get()",
        "return atAckTimeout(c) && h->getSequenceNumber().get() + 1",
        "signal=retryLimitReached",
    )
)


def substitute(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected a unique match for {old!r}")
    return source.replace(old, new)


def probe(case):
    key, stem, run, old, new, expected, mode = case
    (path,) = Path("tests").rglob(stem + ".test")
    source = path.read_text()
    with (
        tempfile.NamedTemporaryFile(
            "w", dir=path.parent, suffix=".test", prefix="ReviewControl"
        ) as tmp,
        tempfile.TemporaryDirectory() as work,
    ):
        if key in ("ActionPointNull", "NullFrameNull"):
            header = Path(work) / "FlexRayTestSupport.h"
            header.write_text(
                substitute((path.parent / header.name).read_text(), old, new)
            )
            source = substitute(source, '"FlexRayTestSupport.h"', f'"{header}"')
        else:
            source = substitute(source, old, new)
        if stem.startswith("Sumo"):
            # opp_test uses the temporary fixture name as its NED namespace.
            source = substitute(
                source, f"namespace {stem} {{", f"namespace {Path(tmp.name).stem} {{"
            )
        tmp.write(source)
        tmp.flush()
        result = subprocess.run(
            ["tests/run-test", "--runs", str(run), tmp.name],
            env=dict(os.environ, MODE=mode),
            text=True,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    diagnostic = next(
        (
            line
            for line in result.stdout.splitlines()
            if expected in line and ("reason:" in line or "Error:" in line)
        ),
        None,
    )
    if result.returncode != 1 or not diagnostic:
        raise RuntimeError(f"{mode} {key} unexpected result: {result.stdout[-1800:]}")
    return f"{mode} {key} {diagnostic.strip()}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--only", nargs="+", help="Run selected control names")
    args = parser.parse_args()
    checks = [
        (key, "Iso11898ControllerDecisions", 1, old, new, expected, mode)
        for key, old, new, expected in cases
        for mode in ("release", "debug")
    ]
    checks.extend(
        (key, "Iso11898" + stem, 0, old, new, expected, "release")
        for key, stem, old, new, expected in outcomes
    )
    checks.extend((*case, "release") for case in controls)
    if args.only:
        checks = [case for case in checks if case[0] in args.only]
        if set(args.only) != {case[0] for case in checks}:
            parser.error("Unknown control name")
    with ThreadPoolExecutor(args.jobs) as pool:
        for message in pool.map(probe, checks):
            print(message, flush=True)


if __name__ == "__main__":
    main()
