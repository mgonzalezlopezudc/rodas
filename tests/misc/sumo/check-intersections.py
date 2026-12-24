#!/usr/bin/env python3
"""Verify two signal-control experiments and report every completed SUMO trip."""

import argparse
import csv
from decimal import Decimal
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET


SCENE = Path(__file__).resolve().parents[3] / "showcases/wireless/itsg5/sumo"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_vectors(path):
    """Keep the event number and timestamp so synchronous requests can be tied to receptions."""
    selected = {}
    samples = {}
    with path.open() as stream:
        for line in stream:
            fields = line.split()
            if not fields:
                continue
            if fields[0] == "vector":
                _, index, module, name, columns = fields
                signal = name.split(":")[0]
                if signal in {"priorityRequested", "mapemReceived", "spatemReceived", "speedAdvice", "movementPhase"}:
                    require(columns == "ETV", f"Missing event numbers for {name}")
                    require((module, signal) not in samples, f"Duplicate vector for {module}.{signal}")
                    selected[index] = (module, signal)
                    samples[module, signal] = []
            elif fields[0] in selected:
                index, event, time, value = fields
                samples[selected[index]].append((int(event), Decimal(time), Decimal(value)))
    return samples


def run(config, output, backend):
    directory = output / config
    directory.mkdir(parents=True, exist_ok=True)
    corridor = config.startswith("Corridor")
    # Keep the original route, signal program and step length. Add trip
    # reporting in the run directory so concurrent runs cannot share files.
    scenario = ET.parse(SCENE / ("priority.sumocfg" if corridor else "advice.sumocfg"))
    for item in scenario.find("input"):
        item.set("value", str(SCENE / item.attrib["value"]))
    emissions = ET.SubElement(scenario.getroot(), "output")
    ET.SubElement(emissions, "tripinfo-output", value=str(directory / "trips.xml"))
    devices = ET.SubElement(scenario.getroot(), "emissions")
    ET.SubElement(devices, "device.emissions.probability", value="1")
    scenario.write(directory / "scenario.sumocfg")
    # Keep the application and signal program active in the paired no-reception runs.
    base = config.removesuffix("NoDelivery")
    vectors = directory / "observations.vec"
    command = [
        "rodas", "-u", "Cmdenv", "-f", "intersection.ini", "-c", base, "-r", "0",
        "--sim-time-limit=60s", "--cmdenv-express-mode=false", "--cmdenv-event-banners=false",
        "--cmdenv-log-prefix=%e|%t|%M|", f"--output-vector-file={vectors}",
        "--*.vehicle[*].**.cmdenv-log-level=warn", "--*.roadside.wlan.**.cmdenv-log-level=warn",
        "--*.roadside.cam.cmdenv-log-level=info", "--*.nodeManager.cmdenv-log-level=detail",
        "--*.radioMedium.**.cmdenv-log-level=warn",
        "--*.sumoManager.cmdenv-log-level=detail", f'--*.sumoManager.backend="{backend}"',
        f'--*.sumoManager.sumoConfiguration="{directory / "scenario.sumocfg"}"', f"--result-dir={directory}",
    ]
    if not corridor:
        command.extend(["--*.vehicle[*].mapem.mapemReceived.result-recording-modes=vector(packetBytes)",
                        "--*.vehicle[*].spatem.spatemReceived.result-recording-modes=vector(packetBytes)"])
    if config != base:
        # Put the specific eventlog rule ahead of the catchall in an INI.
        # OMNeT++ sorts command-line wildcard keys before matching them.
        recording = directory / "radio.ini"
        recording.write_text("[General]\n**.wlan.radio.module-eventlog-recording = true\n"
                             "**.module-eventlog-recording = false\n")
        command.extend(["-f", str(recording), "--record-eventlog=true", f"--eventlog-file={directory / 'radio.elog'}",
                        "--**.cam.cmdenv-log-level=info", "--**.wlan.radio.cmdenv-log-level=info"])
        receiver = "roadside" if corridor else "vehicle[*]"
        command.append(f"--*.{receiver}.wlan.radio.receiver.sensitivity=-1dBm")
    log = directory / "simulation.log"
    with log.open("w") as stream:
        result = subprocess.run(command, cwd=SCENE, stdout=stream, stderr=subprocess.STDOUT, timeout=90)
    require(result.returncode == 0, f"{config} failed. See {log}")
    trips = read_trips(directory, config, corridor)
    records = []
    cams = {}
    with log.open() as stream:
        for line in stream:
            if match := re.search(r"\bSUMO (.*)$", line):
                records.append(match[1].split())
            elif match := re.match(r"(\d+)\|([\d.]+)\|ItsG5Priority\.roadside\.cam\|Received CAM treeId=\d+ stationId=(\d+) ", line):
                cams[int(match[1]), Decimal(match[2])] = int(match[3])
    require(any(record[0] == "step" for record in records), f"No traffic trace in {log}")
    if config != base:
        check_sender(directory / f"{base}-#0.sca", corridor)
    return trips, records, read_vectors(vectors), cams


def read_trips(directory, config, corridor):
    trips = {}
    for trip in ET.parse(directory / "trips.xml").findall("tripinfo"):
        vehicle = trip.attrib["id"]
        require(vehicle not in trips, f"Duplicate trip for {vehicle} in {config}")
        trips[vehicle] = {
            "travel_s": float(trip.attrib["duration"]),
            "stops": int(trip.attrib["waitingCount"]),
            "waiting_s": float(trip.attrib["waitingTime"]),
            "fuel_mg": float(trip.find("emissions").attrib["fuel_abs"]),
        }
    expected = {"emergency", "ordinary1", "ordinary2"} if corridor else {"west", "south"}
    require(trips.keys() == expected, f"Incomplete trips in {config}")
    return trips


def check_sender(scalar, corridor):
    lines = scalar.read_text().splitlines()
    if corridor:
        emergency = [line.split()[1] for line in lines if re.fullmatch(
            r"par ItsG5Priority\.vehicle\[\d+\]\.cam stationId 501", line)]
        require(len(emergency) == 1, "Missing or ambiguous emergency CAM sender")
        expected = [(emergency[0], "camGenerated")]
    else:
        expected = [(f"ItsG5Intersection.roadside.{service}", service + "Submitted")
                    for service in ("mapem", "spatem")]
    for module, signal in expected:
        counts = [int(line.split()[3]) for line in lines if line.startswith(f"scalar {module} {signal}:count ")]
        require(len(counts) == 1 and counts[0] > 0, f"Missing {signal} activity in the blocked run")


    directory = scalar.parent
    log = (directory / "simulation.log").read_text()
    events = (directory / "radio.elog").read_text()
    run = lines[1].removeprefix("run ")
    with (directory / "observations.vec").open() as stream:
        vector_run = next(line.strip()[4:] for line in stream if line.startswith("run "))
    require(events.startswith("SB ") and events.partition("\n")[0].endswith(" rid " + run)
            and f"Assigned runID={run}\n" in log and vector_run == run, "Mixed blocked-run evidence")
    if corridor:
        sender = emergency[0].removesuffix(".cam")
        receiver = "ItsG5Priority.roadside"
        packets = {"CAM": r"Generated CAM treeId=(\d+) stationId=501 "}
    else:
        sender = "ItsG5Intersection.roadside"
        hosts = re.findall(r"SUMO created host (\w+) ", log)
        receiver = f"ItsG5Intersection.vehicle[{hosts.index('west')}]"
        packets = {name: rf"Submitted {name} treeId=(\d+) to MAC " for name in ("MAPEM", "SPATEM")}
    # Each reception event names its causing transmission event. A radio
    # clone on that event preserves the application packet's tree ID.
    transmissions = {}
    seen = {kind: set() for kind in packets}
    for block in re.split(r"(?=^E # )", events, flags=re.M):
        event = re.match(r"E # (\d+) t \S+ m (\d+) ce (-?\d+) msg (-?\d+)", block)
        if not event:
            continue
        number, radio, cause, message = event.groups()
        for kind in packets:
            signal = f"(inet::physicallayer::WirelessSignal){kind} "
            if f"|{sender}.wlan.radio|Transmission started: {signal}" in block:
                trees = set(re.findall(rf"^CL id \d+ tid (\d+) .* m {radio} .* cid {message}$", block, re.M))
                if trees:
                    require(len(trees) == 1, f"Ambiguous {kind} transmission")
                    transmissions[number] = kind, trees.pop()
            if f"|{receiver}.wlan.radio|Reception started: not attempting {signal}" in block and cause in transmissions:
                sent_kind, tree = transmissions[cause]
                require(sent_kind == kind and tree not in seen[kind], f"Unexpected blocked {kind} signal")
                seen[kind].add(tree)
    # The roadside sender continues broadcasting after west leaves.
    active = log if corridor else log.split("SUMO removed host west")[0]
    for kind, pattern in packets.items():
        submitted = re.findall(pattern, active)
        require(submitted and len(submitted) == len(seen[kind]) and set(submitted) == seen[kind],
                f"Missing {kind} radio transmission or blocked reception")


def check_slowdown(records, commands):
    # In intersection.net.xml westIn_0 ends at x=144.40, controlled by link index 1.
    first = next(iter(commands))
    command = Decimal(commands[first][3])
    samples = {}
    signals = {}
    for fields in records:
        if fields[0] == "step":
            step = Decimal(fields[1])
        elif fields[:2] == ["signal", "crossing"]:
            signals[step] = fields[2][1]
        elif fields[:2] == ["sample", "west"]:
            samples[step] = Decimal(fields[2]), Decimal(fields[5])
    start = Decimal(first)
    response = start + Decimal("0.1")
    x, speed = samples[start]
    new_x, new_speed = samples[response]
    require(signals[start] == signals[response] == "r" and x < new_x < Decimal("144.4")
            and new_speed == command < speed, "No west slowdown on the red approach one step after advice")


def check_advice(config, records, vectors):
    requests = [r for r in records if r[:2] == ["set", "speed"]]
    releases = [r for r in records if r[:2] == ["released", "speed"]]
    commands = {}
    for fields in records:
        if fields[0] == "step":
            step = fields[1]
        if fields[:2] in (["set", "speed"], ["released", "speed"]):
            require(step not in commands, f"Two speed commands in step {step} of {config}")
            commands[step] = fields
    # Dynamic host indices follow the creation order logged by SumoNodeManager.
    hosts = [r[2] for r in records if r[:2] == ["created", "host"]]
    require(sorted(hosts) == ["south", "west"], f"Missing intersection hosts in {config}")
    west = f"ItsG5Intersection.vehicle[{hosts.index('west')}]"
    maps = vectors[west + ".mapem", "mapemReceived"]
    states = vectors[west + ".spatem", "spatemReceived"]
    advice = vectors[west + ".observer", "speedAdvice"]
    if config == "IntersectionSpeedAdviceNoDelivery":
        require(not maps and not states and not advice, "Blocked west receiver obtained messages or advice")
    if config in ("IntersectionNoAdvice", "IntersectionSpeedAdviceNoDelivery"):
        require(not requests and not releases, "Unadvised vehicle received a command")
    else:
        require(requests and releases, f"Missing speed advice or withdrawal in {config}")
        require(all(r[2] == "west" and 0 < float(r[3]) < 6 for r in requests), "Invalid advice target")
        require(all(r[2] == "west" for r in releases), "Wrong release target")
        check_slowdown(records, commands)
    if config == "IntersectionSpeedAdvice":
        require(maps and states and advice, "Missing west MAPEM, SPATEM or speed observations")
        first = next(iter(commands))
        tick = Decimal(first)
        # Advice computed in the tick itself is queued for the next step.
        pending = [row for row in advice if row[1] < tick]
        require(pending and pending[0][1] >= tick - Decimal("0.1"), "First advice missed its command tick")
        event, time, speed = pending[-1]
        phases = vectors[west + ".observer", "movementPhase"]
        require(maps[0][1] <= time and states[0][1] <= time and (event, time, 3) in phases and
                any(row[:2] == (event, time) for row in maps + states) and
                0 < speed < 6, "West advice did not follow a received red phase before the first command")
        # Cmdenv writes the SUMO request to six significant digits.
        require(Decimal(commands[first][3]) == Decimal(format(speed, ".6g")),
                "First west command differs from the pending speed advice")
    return commands


def check_priority(config, records, vectors, cams):
    changes = []
    for record in records:
        if record[0] == "step":
            step = Decimal(record[1])
        elif record[:2] == ["set", "phase"]:
            changes.append((step, *record[2:]))
    requests = [] if config == "CorridorFixed" else vectors["ItsG5Priority.priority", "priorityRequested"]
    if config == "CorridorPriorityNoDelivery":
        require(not cams, "Blocked roadside receiver still received CAMs")
    else:
        require(501 in cams.values() and 999 not in cams.values(), f"Unexpected roadside CAM population in {config}")
    if config == "CorridorPriority":
        require([(light, phase) for _, light, phase in changes] == [("first", "1"), ("second", "1")] and
                [index for _, _, index in requests] == [0, 1], f"Wrong priority requests or commands {changes}")
        for (event, time, _), (step, light, _) in zip(requests, changes):
            require(cams.get((event, time)) == 501 and step - Decimal("0.1") <= time < step,
                    f"{light} phase change at {step} did not follow an emergency CAM in the previous step")
        for command, light, _ in changes:
            samples = []
            step = None
            for record in records:
                if record[0] == "step":
                    step = Decimal(record[1])
                elif record[:2] == ["signal", light]:
                    require(step is not None, f"{light} signal precedes its step")
                    samples.append((step, record[2]))
            states = [state for _, state in samples]
            first_yellow = states.index("yr")
            first_green = states.index("rG")
            require(samples[:first_yellow] == [(Decimal(i) / 10, "Gr") for i in range(1, int(command * 10) + 1)]
                    and samples[first_yellow][0] == command + Decimal("0.1"),
                    f"{light} did not change from main-road red on the step following the command")
            yellow = samples[first_yellow:first_green]
            require(samples[first_green][0] < Decimal(10) and len(yellow) == 20 and
                    all(state == "yr" and time == yellow[0][0] + Decimal(i) / 10
                        for i, (time, state) in enumerate(yellow)) and
                    samples[first_green][0] == yellow[0][0] + Decimal(2),
                    f"{light} has no early main-road green with a full 2 s clearance")
    else:
        require(not changes and not requests, f"Unexpected changes in {config}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--backend", choices=("embedded", "traci"), default="embedded")
    args = parser.parse_args()
    output = args.output.resolve()
    results = {}
    commands = {}
    for config in ("IntersectionNoAdvice", "IntersectionPerfectAdvice", "IntersectionSpeedAdvice",
                   "IntersectionSpeedAdviceNoDelivery", "CorridorFixed", "CorridorUnmatched", "CorridorPriority",
                   "CorridorPriorityNoDelivery"):
        trips, records, vectors, cams = run(config, output, args.backend)
        if config.startswith("Intersection"):
            commands[config] = check_advice(config, records, vectors)
        else:
            check_priority(config, records, vectors, cams)
        results[config] = trips
        print(config, trips, flush=True)
    require(results["IntersectionSpeedAdviceNoDelivery"] == results["IntersectionNoAdvice"],
            "Blocked advice changed the unadvised trips")
    require(results["CorridorPriorityNoDelivery"] == results["CorridorFixed"],
            "Blocked CAMs changed the fixed corridor trips")
    require(results["CorridorFixed"] == results["CorridorUnmatched"], "Unmatched station affected traffic")
    require(commands["IntersectionSpeedAdvice"] == commands["IntersectionPerfectAdvice"],
            "The clear radio path changed controller commands at SUMO step boundaries")
    for config in ("IntersectionSpeedAdvice", "IntersectionPerfectAdvice"):
        require(results[config]["west"]["waiting_s"] < results["IntersectionNoAdvice"]["west"]["waiting_s"],
                f"Waiting time did not decrease for the west vehicle in {config}")
        require(results[config]["south"] == results["IntersectionNoAdvice"]["south"],
                f"The green approach changed in {config}")
    require(results["CorridorPriority"]["emergency"]["travel_s"] < results["CorridorFixed"]["emergency"]["travel_s"],
            "The emergency vehicle did not benefit in the test corridor")
    with (output / "trips.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["config", "vehicle", "travel_s", "stops", "waiting_s", "fuel_mg"])
        writer.writeheader()
        for config, trips in results.items():
            for vehicle, values in sorted(trips.items()):
                writer.writerow(dict(config=config, vehicle=vehicle, **values))


if __name__ == "__main__":
    main()
