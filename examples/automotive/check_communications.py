# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the five communication comparisons in isolated Cmdenv result directories."""
import argparse
import math
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
ITS = ROOT / "showcases/wireless/itsg5"
AUTO = ROOT / "examples/automotive"


def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)


class Run:
    def __init__(self, base, directory, name, ini="omnetpp.ini", run=0, limit=None):
        self.name = f"{name}-{run}"
        folder = base / self.name
        folder.mkdir()
        command = ["rodas", "--release", "-u", "Cmdenv", "-f", ini, "-c", name,
                   "-r", str(run), f"--result-dir={folder}"]
        if limit:
            command.append(f"--sim-time-limit={limit}")
        with (folder / "run.log").open("w") as log:
            subprocess.run(command, cwd=directory, stdout=log, stderr=subprocess.STDOUT, check=True)
        self.log = (folder / "run.log").read_text()
        self.totals = {}
        self.counts = {}
        self.samples = {}
        sca, = folder.glob("*.sca")
        vec, = folder.glob("*.vec")
        for line in sca.read_text().splitlines():
            if line.startswith("scalar "):
                _, module, signal, value = line.split(maxsplit=3)
                if signal.endswith(":sum") and signal.startswith("canBus"):
                    self.totals[module.partition(".")[2], signal[:-4]] = float(value)
                if signal.endswith(":count"):
                    self.counts[module.partition(".")[2], signal[:-6]] = int(value)
        ids = {}
        with vec.open() as stream:
            for line in stream:
                if line.startswith("vector "):
                    _, index, module, signal, *_ = line.split()
                    ids[index] = module.partition(".")[2], signal.split(":")[0]
                    self.samples[ids[index]] = []
                elif line[0].isdigit():
                    index, _, time, value = line.split()
                    self.samples[ids[index]].append((float(time), float(value)))

    def values(self, module, signal):
        return [v for _, v in self.samples[module, signal]]

    def count(self, module, signal, expected):
        actual = self.counts[module, signal]
        require(actual == expected, f"{self.name} {module}.{signal}: {actual} != {expected}")


def perception(base):
    for name in ["Unwarned", "D2D", "Onboard", "MatchedDenm", "MatchedBlocked"]:
        run = Run(base, ITS / "salzburg", name, limit="3.2s")
        margins = dict(run.samples["detector", "turningDistance"])
        warned = name not in ("Unwarned", "MatchedBlocked")
        require(margins[2.65] > 0 and (margins[2.95] > 0 if warned else margins[2.95] < 0), name)
        if name != "Unwarned":
            run.count("onboard.peer[1].host", "brakeApplied", int(warned))
        print(name, margins[2.65], margins[2.95])
    for name, command, stale in [("Cpm", 1, 0), ("CpmLoss", 0, 0), ("CpmBlocked", 0, 0),
                                 ("CpmAtLimit", 1, 0), ("CpmOverLimit", 0, 1)]:
        run = Run(base, ITS / "salzburg", name, limit="3.2s" if name == "Cpm" else "1.6s")
        if name == "Cpm":
            margins = dict(run.samples["detector", "turningDistance"])
            require(margins[2.65] > 0 and margins[2.95] > 0, name)
            print(name, margins[2.65], margins[2.95])
        run.count("roadside.denm", "denmSubmitted", 0)
        run.count("onboard.source.app[0]", "brakeCommand", command)
        run.count("onboard.peer[1].host", "brakeApplied", command)
        run.count("car.risk", "staleReport", stale)
        require(run.counts["roadside.cpm", "reportSubmitted"] > 0, name)
        require((run.counts["car.cpm", "reportReceived"] > 0) == (name != "CpmLoss"), name)
        if name.endswith("Limit"):
            times = run.samples["car.risk", "decisionAge"]
            require(len(times) == 1 and times[0][0] == 1.35 and
                    math.isclose(times[0][1], 0.250 + stale / 1000, abs_tol=1e-12), name)
        print(name, run.samples["onboard.peer[1].host", "brakeApplied"])


def protection(base):
    reference = Run(base, AUTO / "platform", "DomainFd")
    bus = ("onboard.bus", "canBusDataTime")
    for name, index, result in [("Protected", 0, 0), ("Fault", 0, 4), ("Bypass", 0, 4),
                                ("Fault", 1, 2), ("Fault", 2, 1), ("Fault", 3, 3)]:
        run = Run(base, AUTO / "platform", name, run=index)
        if name == "Protected":
            require(run.totals[bus] > reference.totals[bus], "CAN occupancy")
            print("CAN data phase (s)", reference.totals[bus], run.totals[bus])
        host = "onboard.peer[1].host"
        states = run.values(host, "receiverState")
        checks = run.values(host, "profileResult")
        require(states[:3] == [1, 2, 2] and checks[:3] == [0, 0, 0], run.name)
        require(checks[[3, 3, 4, 5][index]] == result, run.name)
        require(re.search(r"BrakeActuation .*serial=3 .*disposition=cancel", run.log), run.name)
        applied = re.findall(r"BrakeActuation .*serial=4 .*deceleration=([0-9.]+) disposition=apply", run.log)
        expected = ["4.5"] if name == "Protected" else ["4.4"] if name == "Bypass" else []
        require(applied == expected, run.name)
        if index == 0:
            payloads = re.findall(r"Gateway event=(ingress|forward) .* serial=4 payload=([0-9a-f]+)", run.log)
            intact = "61bc03040000007d03e82d00"
            forwarded = intact if name == "Protected" else "61bc03040000007d03e82c00"
            require(payloads == [("ingress", intact), ("forward", forwarded)], run.name)
            require(re.findall(r"Profile5 counter=3 serial=4 result=(\d+) state=2", run.log)
                    == [str(result)], run.name)
        require(re.search(r"BrakeActuation .*serial=8 .*disposition=(?:apply|update)", run.log), run.name)
        print(run.name, checks, applied)


def priority(base):
    advice = Run(base, ITS / "sumo", "AdviceWithdrawn", ini="intersection.ini")
    observer = "vehicle[1].observer"
    bounds = advice.samples[observer, "movementTimingBound"]
    previous, current = next((a, b) for a, b in zip(bounds, bounds[1:]) if a[0] < 2 <= b[0])
    t = current[0]
    phase = dict(advice.samples[observer, "movementPhase"])
    speed = dict(advice.samples[observer, "speedAdvice"])
    age = dict(advice.samples[observer, "movementObservationAge"])
    require(previous[1] == 9 and current[1] == -1 and phase[previous[0]] == phase[t] == 3
            and 0 < speed[previous[0]] < 6 and speed[t] == -1 and 0 <= age[t] < 0.001, "AdviceWithdrawn")
    print("AdviceWithdrawn", previous, current)
    for name in ["Requests", "RequestTie", "RequestCancel", "RequestLost", "RequestOneMap",
                 "RequestSide", "RequestReversed", "RequestNatural", "RequestUpdate"]:
        run = Run(base, ITS / "sumo", name, ini="intersection.ini")
        east, side = "vehicle[0].request", "vehicle[3].request"
        replies = re.findall(r"Priority reply intersection=42 station=(\d+) decision=4\b", run.log)
        winner = [] if name in ("RequestCancel", "RequestLost", "RequestNatural") else [
            "502" if name == "RequestSide" else "501"]
        require(replies == winner, name)
        if name in ("Requests", "RequestReversed"):
            order = [502, 501] if name == "RequestReversed" else [501, 502]
            require(run.values("roadside.control", "requestReceived") == order, name)
        if name in ("RequestUpdate", "RequestNatural"):
            run.count("sumoManager", "phaseDiscarded", 2 if name == "RequestUpdate" else 1)
        if name == "RequestCancel":
            run.count("sumoManager", "phaseSubmitted", 0)
            run.count("sumoManager", "phaseDiscarded", 2)
            require(4 not in run.values(east, "decision"), name)
        else:
            phases = run.samples["roadside.control", "observedPhase"]
            sequence = [2, 3, 0] if name == "RequestSide" else [0, 1, 2]
            require([v for _, v in phases] == sequence, name)
            require(math.isclose(phases[2][0] - phases[1][0], 2, abs_tol=1e-12), name)
            if name in ("RequestNatural", "RequestSide"):
                run.count("sumoManager", "phaseSubmitted", int(name == "RequestSide"))
                print(name, phases)
                continue
            grants = [t for t, v in run.samples[east, "decision"] if v == 4]
            require(len(grants) == (2 if name in ("Requests", "RequestTie", "RequestReversed", "RequestUpdate") else 1), name)
            if name in ("Requests", "RequestTie", "RequestReversed", "RequestUpdate"):
                require(grants[0] > phases[1][0] and run.values(side, "decision")[0] == 5, name)
                for module in [east, side]:
                    delays = run.values(module, "responseDelay")
                    require(delays and all(0 < value < 0.1 for value in delays), name)
        print(name, run.samples[east, "decision"])


def ethernet(base):
    for name, expected in [("Events", 248), ("Stream", 248), ("MulticastEvents", 248),
                           ("Telemetry", 248), ("CorruptTelemetry", 0), ("NoAck", 0),
                           ("Retry", 248), ("RetryLimit", 0), ("Reboot", 248), ("StopEvents", 58)]:
        run = Run(base, AUTO / "someip", name, ini="events.ini")
        run.count("client.app[0]", "sampleAccepted", expected)
        if name == "Retry":
            run.count("client.app[0]", "subscribeSent", 8)
        if name == "RetryLimit":
            # The next cyclic Offer is outside this 2.5 s run.
            sends = run.samples["client.app[0]", "subscribeSent"]
            require(len(sends) == 3 and all(ttl == 1 for _, ttl in sends), name)
            require(all(round((t - sends[0][0]) * 1e12) == i * 50_000_000_000
                        for i, (t, _) in enumerate(sends)), name)
            require(run.values("server.app[0]", "subscriptionCount") == [1] * 109 + [0] * 139, name)
        if name == "Reboot":
            run.count("client.app[0]", "rebootDetected", 1)
        print(name, expected)
    for name in ["Zonal", "Scheduled", "LateWindow", "Synchronized", "OffsetClock", "Replication", "Control",
                 "Edge", "EdgeLin", "SharedShort", "SharedLong", "SharedZeroGap", "SharedUnlimited",
                 "SharedLowPriority"]:
        run = Run(base, AUTO / "diagnostics", name, ini="zonal.ini")
        can = name == "Control" or name.startswith(("Shared", "Edge"))
        host = "motor.app[0]" if can else "actuator.app[0]"
        ids = list(range(1, 14))
        require(run.values("server.app[0]", "sampleCreated") == ids, name)
        require(run.values("client.app[0]", "sampleAccepted") == ids, name)
        require(run.values(host, "actuated") == ids, name)
        delays = run.values(host, "delay")
        created = run.samples["server.app[0]", "sampleCreated"]
        accepted = run.samples["client.app[0]", "sampleAccepted"]
        delivered = run.samples[host, "actuated"]
        require(len(delays) == len(ids), name)
        late = []
        for (start, sample), (receipt, _), (end, _), delay in zip(created, accepted, delivered, delays):
            require(start < receipt < end and round((end - start) * 1e12) == round(delay * 1e12), name)
            if round(delay * 1e12) > 2_000_000_000:
                late.append(sample)
        require(late == (ids if name == "LateWindow" else []), name)
        require(run.values(host, "late") == late, name)
        if name.startswith("Edge"):
            cpu = "control.app[0].cpu"
            run.count(cpu, "ecuReleased", 28 if name == "EdgeLin" else 13)
            if name == "EdgeLin":
                run.count("lin", "linFrame", 15)
                require(max(run.values(cpu, "ecuLatency")) > 0.0001, name)
        if name == "Replication":
            merger = "backbone.bridging.streamRelay.merger"
            run.count(merger, "droppedPackets", 6)
            for direction in ("incoming", "outgoing"):
                packets = [t for t, bits in run.samples[merger, direction + "PacketLengths"] if bits == 432]
                for start, sample in run.samples["server.app[0]", "sampleCreated"]:
                    copies = 2 if direction == "incoming" and start < 0.080 else 1
                    require(sum(start <= t < start + 0.002 for t in packets) == copies,
                            f"{direction} copies for sample {sample}")
        if name.startswith("Shared"):
            require(run.counts["tester.app[0]", "responseDelay"] > 0, name)
        print(name, "max subscriber delay (s)", max(t - s for (s, _), (t, _) in zip(created, accepted)),
              "max actuator delay (s)", max(delays), "late", len(late))

    for name in ["TwoClients", "TwoMulticast"]:
        run = Run(base, AUTO / "diagnostics", name, ini="zonal.ini")
        require(run.values("client.app[0]", "sampleAccepted") == list(range(1, 249)), name)
        expected = list(range(1, 100)) + list(range(160, 249))
        require(run.values("standby.app[0]", "sampleAccepted") == expected, name)
        require(run.values("server.app[0]", "subscriptionCount") == [2] * 99 + [1] * 60 + [2] * 89, name)
        print(name, "second subscriber resumes at sample 160")

    # Work in integer simulation ticks. A tolerance of 1 ps would
    # incorrectly accept the same wheel start in all three controls.
    for name, shift, camera, wheel in [
            ("GuardFit", 0, 25798720000, 25900000000),
            ("GuardLate", 1, 26000000000, 25900000000),
            ("NoGuard", 1, 25798720001, 25900000001)]:
        run = Run(base, AUTO / "diagnostics", name, ini="zonal.ini")
        link = "zone.eth[0]"
        queue = link + ".macLayer.queue.queue"
        arrivals = run.samples[queue + "[0]", "incomingPacketLengths"]
        require((25798720000 + shift, 9968) in [(round(t * 1e12), v) for t, v in arrivals], name)
        starts = [round(t * 1e12) for t, v in run.samples[link + ".phyLayer.transmitter", "transmitting"] if v]
        for index, length, tick in [(0, 9968, camera), (1, 576, wheel)]:
            pulls = run.samples[f"{queue}[{index}]", "outgoingPacketLengths"]
            require((tick, length) in [(round(t * 1e12), v) for t, v in pulls] and tick in starts, name)
        print(name, "camera and wheel starts (ps)", camera, wheel)


def arbitration(base):
    def ticks(run, module, signal):
        return [round(t * 1e6) for t, _ in run.samples[module, signal]]

    config = AUTO / "diagnostics"
    ecu = "ecu.can[0].mac"
    brake = "brake.can[0].mac"
    baseline = Run(base, config, "Occupied")
    start = ticks(baseline, ecu, "canArbitrationWon")[0]
    require(start == 11376, "first diagnostic transmission")
    for name, win, received in [("Before", start, 11594), ("BeforeControl", start, 11594),
                                ("After", 11608, 11826), ("AfterControl", 11400, 11618),
                                ("AtDeadline", 11608, 11826)]:
        run = Run(base, config, name)
        require(ticks(run, brake, "canArbitrationWon") == [win], name)
        require(ticks(run, "sink.app[0]", "packetReceived") == [received], name)
        run.count("sink.app[0]", "canDeadlineMissed", int(name == "After"))
        if name == "Before":
            require(ticks(run, ecu, "canArbitrationAttempt")[0] == start and
                    ticks(run, ecu, "canArbitrationWon")[0] > win, name)
        elif name in ("After", "AtDeadline"):
            require(ticks(run, ecu, "canArbitrationWon")[0] == start, name)
        print(name, "brake win and delivery (us)", win, received)


def diagnostics(base):
    arbitration(base)
    tester = "tester.app[0]"
    for name in ["BeforeActivation", "BadVersion", "RetryRead"]:
        run = Run(base, AUTO / "diagnostics", name)
        run.count(tester, "ackDelay", int(name != "BadVersion"))
        run.count(tester, "responseDelay", int(name != "BadVersion"))
        require(run.values(tester, "headerNack") == ([0] if name == "BadVersion" else []), name)
        require(run.values(tester, "rejection") == ([8] if name == "RetryRead" else []), name)
        if name == "RetryRead":
            require(run.samples[tester, "rejection"][0][0] < run.samples[tester, "ackDelay"][0][0], name)
        print(name, run.values(tester, "headerNack"), run.values(tester, "rejection"))
    late = Run(base, AUTO / "diagnostics", "LateRead")
    late.count("adapter.app[0]", "responseDelay", 0)
    require(late.samples["adapter.app[0]", "timedOut"] == [(0.02, 1)], "LateRead")
    long_can = Run(base, AUTO / "diagnostics", "LongCan")
    long_can.count("adapter.app[0]", "timedOut", 0)
    start, = long_can.samples["adapter.isotp", "receptionStarted"]
    finish, = long_can.samples["adapter.app[0]", "responseDelay"]
    require(0.010 < start[0] < 0.015 < finish[0] and finish[1] > 0.005, "LongCan")
    print("LongCan", start, finish)
    reconnect = Run(base, AUTO / "diagnostics", "Reconnect")
    require(re.findall(r"\|DiagnosticNetwork\.ecu\.app\[0\]\|ECU prepared response=([a-f0-9]+)\b", reconnect.log) == ["6212342a", "6212342b"]
            and re.findall(r"\|DiagnosticNetwork\.tester\.app\[0\]\|DoIP response=([a-f0-9]+)\b", reconnect.log) == ["6212342b"]
            and reconnect.values("tester.app[0]", "rejection") == [8], "Reconnect")
    acks = reconnect.samples["tester.app[0]", "ackDelay"]
    refusal, = reconnect.samples["tester.app[0]", "rejection"]
    require(len(acks) == 2 and acks[0][0] < refusal[0] < acks[1][0], "Reconnect timing")
    print("Reconnect", acks, refusal)
    vin = "62f190524f444153303030303030303030303031"
    for name in ["DirectIp", "DirectCan", "Routed", "Slow", "LostFlowControl", "UnknownRoute", "Excluded", "Refused"]:
        run = Run(base, AUTO / "diagnostics", name)
        answers = re.findall(r"(?:DoIP|CAN) response=([a-f0-9]+)", run.log)
        if name in ("UnknownRoute", "Excluded", "Refused"):
            reason = {"UnknownRoute": 3, "Excluded": 6, "Refused": 8}[name]
            require(run.values("tester.app[0]", "rejection") == [reason] and not answers, name)
        elif name == "LostFlowControl":
            run.count("tester.app[0]", "ackDelay", 1)
            run.count("tester.app[0]", "timedOut", 1)
            for host in ("ecu", "adapter"):
                run.count(host + ".app[0]", "transportFailure", 1)
            require(not answers, name)
        else:
            require(answers == [vin], name)
            if name != "DirectCan":
                ack, = run.values("tester.app[0]", "ackDelay")
                delay, = run.values("tester.app[0]", "responseDelay")
                require(0 < ack < delay, name)
            if name == "Slow":
                run.count("tester.app[0]", "pendingResponse", 1)
        print(name, answers)


if __name__ == "__main__":
    phases = [perception, protection, priority, ethernet, diagnostics]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", type=int, choices=range(1, 6))
    args = parser.parse_args()
    (ROOT / "out").mkdir(exist_ok=True)
    base = Path(tempfile.mkdtemp(dir=ROOT / "out", prefix="communications-"))
    print("Results", base, flush=True)
    for index, phase in enumerate(phases, 1):
        if args.phase in (None, index):
            phase(base)
