# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the optional Simu5G examples and check their recorded event sequences."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import re
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "integrations/simu5g/examples"
METRICS = (
    "servingCell cbrRcvdPkt brakeEngaged hazardSent hazardAtRelay hazardRelayed "
    "hazardReceived denmReceived brakeCommand brakeApplied vehicleSpeed "
    "mirrorSelected peerSilence cellularAccepted attempts overlap transmissionSlot feedback retransmissions "
    "reportSent reportReceived speedCommand risk reportRelayed queueDropped queueWait"
).split()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(mode, directory, case, folder, *options):
    folder.mkdir()
    log = folder / f"{case}.log"
    logging = []
    if case in ("NrEdge", "Hybrid", "Pc5", "HybridOneWay") and not options:
        logging.append("--cmdenv-express-mode=false")
    if directory == "braking" and not options:
        logging.append("--sim-time-limit=1.7s")
    with log.open("w") as stream:
        result = subprocess.run(
            [ROOT / "bin/rodas", f"--{mode}", "--simu5g", "-u", "Cmdenv", "-c", case,
             "-r", "0", f"--result-dir={folder}", *logging, *options],
            cwd=EXAMPLES / directory, stdout=stream, stderr=subprocess.STDOUT,
        )
    trace = log.read_text()
    require(result.returncode == 0 and "Simulation time limit reached" in trace, trace[-2000:])
    if "--cmdenv-express-mode=false" in logging:
        sent, = re.findall(r"^.+?\|CellularBraking\.front\.denm\|denmSubmitted payload=([0-9a-f]+)$", trace, re.M)
        accepted, = re.findall(r"^.+?\|CellularBraking\.rear\.denm\|denmReceived payload=([0-9a-f]+)$", trace, re.M)
        require(sent == accepted, f"{case} DENM bytes changed")
        if case != "Pc5":
            for ue in (0, 1):
                payload, = re.findall(rf"^.+?\|CellularBraking\.ue\[{ue}\]\.app\[0\]\|cellularDENM payload=([0-9a-f]+)$",
                                      trace, re.M)
                require(payload == sent, f"{case} UE {ue} payload mismatch")
    query = "type =~ vector AND (" + " OR ".join(f'name =~ "{name}:vector*"' for name in METRICS) + ")"
    output = folder / "vectors.csv"
    subprocess.run(["opp_scavetool", "export", "-F", "CSV-R", "-f", query,
                    "-o", output, folder / f"{case}-#0.vec"], check=True)
    data = {}
    with output.open() as stream:
        for row in csv.DictReader(stream):
            if row["type"] != "vector":
                continue
            require(f"Assigned runID={row['run']}\n" in trace, "Unexpected vector run")
            key = row["module"].split(".", 1)[1], row["name"].split(":")[0]
            require(key not in data, f"Duplicate vector {key}")
            data[key] = list(zip(map(float, row["vectime"].split()),
                                 map(float, row["vecvalue"].split()), strict=True))
    return data


def radio(mode, case, folder):
    data = run(mode, "radio", case, folder)
    cells = data["ue[0].cellularNic.rrc.nrConnectionControl", "servingCell"]
    expected = [1] if case == "Stationary" else [1, 2]
    require([cell for _, cell in cells] == expected, f"{case} serving cells {cells}")
    boundary = cells[-1][0] if case == "Handover" else 3
    for receiver in ("ue[0].app[0]", "server.app[1]"):
        packets = data[receiver, "cbrRcvdPkt"]
        require(packets[0][0] < boundary < packets[-1][0], f"{case} missing traffic at {receiver}")
        before = max(i for i, (t, _) in enumerate(packets) if t < boundary)
        t0, frame = packets[before]
        t1, following = packets[before + 1]
        gap = t1 - t0
        low, high = (0.06, 0.13) if case == "Handover" else (0.015, 0.025)
        require(t1 > boundary and low < gap < high and following == frame + 1,
                f"{case} {receiver} gap {gap}s across frames {frame}, {following}")
    print(case, cells)


def braking(mode, case, folder, *options):
    data = run(mode, "braking", case, folder, *options)
    start, value = data["front.brake", "brakeEngaged"][0]
    onset = 1.21 if case.startswith("Adaptive") or case == "HybridOneWay" else 0.81
    require(value == 1 and start == onset, f"{case} lead brake")
    accepted = data["rear.denm", "denmReceived"]
    commands = data["onboard.source.app[0]", "brakeCommand"]
    applied = data["onboard.peer[1].host", "brakeApplied"]
    sender, recipient = "ue[0].app[0]", "ue[1].app[0]"
    if case.startswith("Adaptive"):
        blocked = case == "AdaptiveBlocked"
        require(data[sender, "mirrorSelected"] == [(start, int(blocked))], f"{case} mirror decision")
        silence = data[sender, "peerSilence"]
        require(not silence if blocked else len(silence) == 1 and silence[0][0] == start and 0 <= silence[0][1] <= .5,
                f"{case} CAM age {silence}")
        if not blocked:
            require(not data[sender, "hazardSent"], f"{case} unexpected NR submission")
    if case.startswith("Pc5"):
        slots = data["pool", "transmissionSlot"]
        require(len(slots) == (1 if case == "Pc5" else 2), f"{case} transmission count")
        if case in ("Pc5Collision", "Pc5Orthogonal"):
            require(slots[0] == slots[1] and [v for _, v in data["pool", "overlap"]] ==
                    [int(case == "Pc5Collision")] * 2, f"{case} co-channel overlap")
        if case == "Pc5Harq":
            (first, ack1), (second, ack2) = data["pool", "feedback"]
            (retry, _), = data["pool", "retransmissions"]
            require(slots[0][0] < first < retry == slots[1][0] < second and ack1 == ack2 == 0,
                    f"{case} NACK and retry order")
    if case in ("Control", "AdaptiveOneWay", "Pc5Collision", "Pc5Harq") or options:
        require(not (accepted or commands or applied), f"{case} unexpected response")
        if options:
            require(len(data["server.app[0]", "hazardAtRelay"]) == 1 and
                    not data["server.app[0]", "hazardRelayed"], "Expected a discarded uplink")
        return
    if case == "Pc5Orthogonal":
        require(len(accepted) == 2 and accepted[0][0] == accepted[1][0], "Expected two concurrent warnings")
    else:
        require(len(accepted) == 1, f"{case} acceptance count")
    received, size = accepted[0]
    (command, _), = commands
    (actuation, _), = applied
    require(size > 0 and start < received <= command < actuation, f"{case} warning and actuation order")
    speeds = data["rear.response", "vehicleSpeed"]
    require(any(t > actuation and speed < 15 for t, speed in speeds), f"{case} rear speed")
    if case == "HybridNrOutage":
        require(data[sender, "hazardSent"] == [(start, 1)] and not data["server.app[0]", "hazardAtRelay"]
                and not data[recipient, "hazardReceived"], f"{case} uplink outage")
    if case.startswith(("Hybrid", "Adaptive", "Nr")):
        direct = case in ("Hybrid", "Adaptive", "HybridNrOutage")
        require(data[recipient, "cellularAccepted"] == [(received, int(not direct))], f"{case} accepted path")
    if case.startswith("Nr") or case in ("Hybrid", "HybridOneWay", "AdaptiveBlocked"):
        relay = "mecHost.independentMecApp[0]" if case == "NrMec" else "server.app[0]"
        (sent, _), = data["ue[0].app[0]", "hazardSent"]
        (uplink, _), = data[relay, "hazardAtRelay"]
        (forwarded, _), = data[relay, "hazardRelayed"]
        (downlink, _), = data["ue[1].app[0]", "hazardReceived"]
        require(start == sent < uplink < forwarded < downlink, f"{case} cellular order")
        require(abs(forwarded - uplink - 0.001) < 1e-12, f"{case} relay delay")
        if case == "NrHandover":
            (initial, first_cell), (transfer, second_cell) = data["ue[0].cellularNic.rrc.nrConnectionControl", "servingCell"]
            require((initial, first_cell, second_cell) == (0, 1, 2) and start < transfer < uplink,
                    "Expected the lead UE to change cells between brake onset and relay ingress")
        if case == "NrCongested":
            traffic = data["ue[1].app[1]", "cbrRcvdPkt"]
            require(traffic[0][0] < start < downlink < traffic[-1][0], "Expected competing traffic")
        if case == "Hybrid":
            require(received < downlink, "Expected early acceptance before cellular arrival")
        else:
            require(received == downlink, f"{case} cellular acceptance time")
    print(case, "acceptance and actuation (ms after lead brake)", (received - start) * 1000, (actuation - start) * 1000)
    return received


def cooperation(mode, case, folder):
    data = run(mode, "braking", case, folder, "-f", "cooperation.ini", "--sim-time-limit=2s")
    relay = "mecHost.independentMecApp[0]"
    sent = data["ue[0].app[0]", "reportSent"]
    forwarded = data[relay, "reportRelayed"]
    dropped = data[relay, "queueDropped"]
    rear = "ue[1].app[0]"
    received = data[rear, "reportReceived"]
    commands = data[rear, "speedCommand"]
    if case.endswith("NoReports"):
        require(not (sent or forwarded or received or commands), f"{case} unexpected cooperation")
    elif case.endswith("Stale"):
        require(sent and dropped and not (forwarded or received or commands), f"{case} expiry")
    elif case.endswith("Overload"):
        require(sent and dropped and forwarded and any(wait > .1 for _, wait in data[relay, "queueWait"]),
                f"{case} queue delay and drops")
    else:
        require(sent[0][0] < forwarded[0][0] < received[0][0] <= commands[0][0], f"{case} report order")
        if case == "MecPerception":
            require(all(value in (0, 1) for _, value in data[rear, "risk"]), "Expected binary risk flags")
            risks = [t for t, risk in data[rear, "risk"] if risk == 1]
            require(risks and commands == [(t, 0) for t in risks], "Expected a stop request for each risk")
        else:
            for follower in (rear, "ue[2].app[0]"):
                limits = data[follower, "speedCommand"]
                require([t for t, _ in limits] == [t for t, _ in data[follower, "reportReceived"]]
                        and min(v for _, v in limits) < 15, f"{case} follower limits at {follower}")
    print(case, "reports", len(received), "speed requests", len(commands))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("debug", "release"), default="release")
    mode = parser.parse_args().mode
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        # Each process has its own output files and embedded SUMO session.
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = {case: pool.submit(radio, mode, case, root / case) for case in ("Stationary", "Handover")}
            for case in ("Control", "ItsG5Only", "Hybrid", "NrMec", "NrEdge", "NrCloud", "NrHandover", "NrCongested",
                         "HybridNrOutage", "HybridOneWay", "Adaptive", "AdaptiveBlocked", "AdaptiveOneWay",
                         "Pc5", "Pc5Collision", "Pc5Orthogonal", "Pc5Harq"):
                jobs[case] = pool.submit(braking, mode, case, root / case)
            jobs["outside"] = pool.submit(braking, mode, "NrEdge", root / "outside", "--*.server.app[0].relevanceRadius=10m")
            jobs["expired"] = pool.submit(braking, mode, "NrEdge", root / "expired", "--*.server.app[0].processingDelay=1100ms")
            for case in ("MecPerception", "MecPerceptionNoReports", "MecPerceptionOverload",
                         "MecPlatoon", "MecPlatoonStale"):
                jobs[case] = pool.submit(cooperation, mode, case, root / case)
            arrivals = {case: job.result() for case, job in jobs.items()}
        require(arrivals["NrCloud"] - arrivals["NrEdge"] >= 0.035, "Expected additional round-trip delay")


if __name__ == "__main__":
    main()
