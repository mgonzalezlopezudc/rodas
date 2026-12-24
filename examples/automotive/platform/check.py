# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the vehicle comparison and check timing against recorded events and vectors."""

import argparse
import csv
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import experiments
from rodas.automotive import campaign
from rodas.automotive.scave import Exporter

if not __debug__:
    raise SystemExit("Run this check without Python optimization (-O or -OO)")

HERE = Path(__file__).resolve().parent
STEPS = (1, 5, 10, 20, 50)
LOADS = (10, 30, 50, 70, 90)
LAYOUTS = ("Distributed", "Domain", "Zonal")
CASES = """
    Distributed Domain Zonal NoWarning DistributedLoad DomainLoad ZonalLoad
    DistributedLate DomainLate ZonalLate DistributedStop DomainStop ZonalStop
    DistributedCut DomainOutage DomainDual DomainCut DomainCutSingle
    ZonalReplicated ZonalCut ZonalSurvivor ZonalFd ZonalFree ZonalGate
    ZonalPreempt ZonalBlocked Compute100us Compute5ms Compute10ms
    Gateway100us Gateway500us Gateway1ms Gateway5ms Cycle2500us Cycle10ms
""".split() + [f"Can{load}" for load in LOADS]


def step_cases(folder):
    # Keep all generated traffic files under the requested results directory.
    original = HERE.parent / "connected" / "cars.sumocfg"
    config = ET.parse(original)
    for entry in config.findall("input/*"):
        entry.set("value", str((original.parent / entry.get("value")).resolve()))
    sections = []
    for step in STEPS:
        config.find("time/step-length").set("value", str(step / 1000))
        path = folder / f"step{step}.sumocfg"
        config.write(path, encoding="utf-8")
        for suffix in ("", "Late"):
            name = f"Step{step}ms{suffix}"
            sections.append(f'[Config {name}]\nextends = Distributed{suffix}\n'
                            f'*.sumoManager.sumoConfiguration = absFilePath("{path.name}")\n')
    (folder / "steps.ini").write_text("\n".join(sections))


def simulate(folder, case):
    command = ["rodas", "--" + experiments.architecture_mode(), "-u", "Cmdenv", "-f", "omnetpp.ini", "-f", folder / "steps.ini",
               "-c", case, "-r", "0", f"--result-dir={folder / 'results'}"]
    log = folder / (case + ".log")
    with log.open("w") as stream:
        run = subprocess.run(command, cwd=HERE, stdout=stream, stderr=subprocess.STDOUT)
    if run.returncode:
        raise RuntimeError(f"{case} failed, see {log}\n{log.read_text()[-800:]}")
    print(f"Completed {case}", flush=True)


def export(folder, cases):
    names = """brakeEngaged brakeCommand brakeApplied brakeReleased ecuLatency branchStateChanged
               vehicleSpeed ecuBusy ecuCompleted ecuDeadlineMissed ecuPreempted ecuDropped linFrame
               canBusNominalTime canBusDataRateTime packetReceived gatewayOutageDropped""".split()
    query = " OR ".join(f'name =~ "{name}:*"' for name in names)
    files = [folder / "results" / f"{case}-#0.{ext}" for case in cases for ext in ("sca", "vec")]
    output = folder / "observations.csv"
    data = {case: {} for case in cases}
    runs = {}
    with Exporter().open(output, files, query) as stream:
        for record in csv.DictReader(stream):
            kind = record["type"]
            if kind not in ("vector", "scalar"):
                continue
            run = record["run"]
            case = run.split("-")[0]
            if runs.setdefault(case, run) != run:
                raise ValueError(f"{case} mixes files from different runs")
            module = record["module"].removeprefix("VehiclePlatform.")
            name = record["name"]
            if kind == "scalar":
                value = float(record["value"])
            else:
                value = list(zip(map(float, record["vectime"].split()), map(float, record["vecvalue"].split()), strict=True))
            if (module, name) in data[case]:
                raise ValueError(f"{case} has duplicate observations for {module}.{name}")
            data[case][module, name] = value
        if set(runs) != set(cases):
            raise ValueError(f"Missing exported results for {sorted(set(cases) - set(runs))}")
    return runs, data


def measure(folder, case, run, data):
    text = (folder / (case + ".log")).read_text()
    network = "VisualizedVehiclePlatform" if case.endswith("Visualized") else "VehiclePlatform"
    case = case.removesuffix("Visualized")
    assert f"Assigned runID={run}\n" in text and "Simulation time limit reached" in text, case
    domain = ("onboard.gateway.ecu", "ecuBusy:timeavg") in data
    zonal = ("uplink.rx.socket", "packetReceived:count") in data
    prefix = "onboard." if domain else ""
    ecu = prefix + "gateway.ecu" if domain else "ecu"
    sink = "onboard.peer[1].host" if domain else "sink"
    bus = prefix + "bus"
    layout = "Domain" if domain else "Zonal" if zonal else "Distributed"
    lost = case in {"DistributedCut", "DomainOutage", "DomainCutSingle", "ZonalCut", "NoWarning"}

    def event(module, name, expected=True):
        samples = data[module, name + ":vector"]
        assert len(samples) == int(expected), (case, name, samples)
        return samples[0][0] if samples else None

    def trace(module, pattern, expected=True):
        records = re.findall(rf"^([0-9.]+)\|{network}\." + re.escape(module) + r"\|" + pattern, text, re.M)
        assert len(records) == int(expected), (case, module, pattern, records)
        return float(records[0]) if records else None

    def delta(start, end):
        return None if start is None or end is None else round((end - start) * 1000, 9)

    (incident, engaged), (ended, released) = data["front.brake", "brakeEngaged:vector"]
    assert (engaged, released) == (1, 0) and incident < ended, case
    accepted = event(prefix + "source.app[0]", "brakeCommand", case != "NoWarning")
    applied = event(sink, "brakeApplied", not lost)
    release = event(sink, "brakeReleased", not lost)
    has_job = case not in {"NoWarning", "DistributedCut"}
    sent = event(ecu, "ecuLatency", has_job)
    # The sole foreground command is serial 1. Its bytes carry the incident
    # time, lifetime and deceleration in addition to the serial.
    generation = round(incident * 1000)
    payload = f"01{generation:08x}{round((ended - incident) * 1000):04x}2d"
    assert accepted == trace(prefix + "source.app[0]", rf"BrakeCommand .* serial=1 generationMs={generation} ",
                             case != "NoWarning"), case
    # Count foreground jobs before filtering their bytes, including in cut runs.
    for stage in ("release", "send"):
        trace(ecu, rf"ECU event={stage} .*kind=foreground ", has_job)
    arrived = trace(ecu, rf"ECU event=release .*kind=foreground .*data={payload} ", has_job)
    assert sent == trace(ecu, rf"ECU event=send .*kind=foreground .*data={payload} ", has_job), case
    if has_job:
        assert incident < accepted < arrived < sent, case
        assert abs(sent - arrived - data[ecu, "ecuLatency:vector"][0][1]) < 1e-10, case
    can_rx = trace("inputStage", f"Platform CAN serial=1 payload={payload} ") if zonal else arrived
    forwarded = (trace("onboard.gateway.host", f"Gateway event=forward .* canId=256 serial=1 payload={payload} ",
                       case != "DomainOutage") if domain else sent)
    if has_job:
        if zonal:
            assert accepted <= can_rx <= arrived, case
        if domain and forwarded is not None:
            assert sent <= forwarded, case
    assert applied == trace(sink, "BrakeActuation ", not lost), case
    if not lost:
        channel = "B" if case == "DomainCut" else "A"
        path = f"FlexRay channel={channel} slot=3" if domain else "Ethernet" if zonal else "CAN"
        assert applied == trace(sink, rf"BrakeActuation .* serial=1 generationMs={generation} "
                                      rf".*disposition=apply path={path}$"), case
    submissions = re.findall(rf"^([0-9.]+)\|{network}\.sumoManager\|SUMO set speed rear ", text, re.M)
    submitted = float(submissions[0]) if submissions else None
    speeds = data["rear.response", "vehicleSpeed:vector"]
    response = next((time for time, speed in speeds if speed < 15 - 1e-8), None)
    if lost:
        assert submitted is None and response is None, case
    else:
        assert forwarded <= applied < submitted < response < release, case
        assert abs(release - ended) < 1e-9, case
        assert abs(response - submitted - speeds[0][0]) < 1e-9, case
    positions = {"front": {}, "middle": {}, "rear": {}}
    sumo_speeds = {}
    pattern = r"^([0-9.]+)\|[^|]+\|SUMO sample (\w+) (\S+) \S+ \S+ (\S+) "
    for t, vehicle, x, speed in re.findall(pattern, text, re.M):
        time = float(t)
        assert time not in positions[vehicle], case
        positions[vehicle][time] = float(x)
        if vehicle == "rear":
            sumo_speeds[time] = float(speed)
    rear = positions["rear"]
    # Mobility notifications may omit unchanged positions while the car stands still.
    step = int(case[4:case.index("ms")]) / 1000 if case.startswith("Step") else 0.1
    assert speeds[0][0] == step, case
    # All selected Stop scenarios run for 5 s; the others run for 2 s.
    # Use the configured horizon, so truncating all three traces cannot pass.
    end = 5 if case.endswith("Stop") else 2
    expected_ticks = {round(i * step, 9) for i in range(1, round(end / step) + 1)}
    assert {round(t, 9) for t in rear} == expected_ticks and all(t in rear for t, _ in speeds), case
    assert speeds[-1][0] == end or case.endswith("Stop") and speeds[-1][1] == 0, case
    assert positions["middle"].keys() == rear.keys() == positions["front"].keys(), case
    recorded = dict(speeds)
    assert [t for t, _ in speeds] == sorted(recorded), case
    previous = None
    for t in sorted(rear):
        speed = sumo_speeds[t]
        if t in recorded:
            assert abs(recorded[t] - speed) < 0.000051, (case, t, recorded[t], speed)
            assert (recorded[t] == 0) == (speed == 0), (case, t)
        else:
            assert case.endswith("Stop") and previous is not None and sumo_speeds[previous] == speed == 0, (case, t)
        if previous is not None:
            # SUMO advances by the new speed times the step. The log prints six significant digits.
            assert abs(rear[t] - rear[previous] - speed * step) < 0.00011, (case, t, speed)
        previous = t
    gap = min(positions["middle"][t] - rear[t] for t in rear if t >= incident)
    front_gap = min(positions["front"][t] - positions["middle"][t] for t in rear if t >= incident)
    stop = next((time for time, speed in speeds if speed < 1e-8), None)
    distance = None
    if stop is not None:
        # The rear travels at a constant 15 m/s before the incident.
        last = max(t for t in rear if t <= incident)
        distance = round(rear[stop] - (rear[last] + 15 * (incident - last)), 5)
    assert (stop is not None) == case.endswith("Stop"), case
    busy = data[bus, "canBusNominalTime:sum"] + data[bus, "canBusDataRateTime:sum"]
    misses = int(data[ecu, "ecuDeadlineMissed:count"])
    assert misses == int(case in {"ZonalBlocked", "Compute5ms", "Compute10ms"}), case
    assert data[ecu, "ecuDropped:count"] == 0, case
    if case.endswith("Load"):
        assert data[ecu, "ecuCompleted:count"] == 401 and abs(data[ecu, "ecuBusy:timeavg"] - 0.2005) < 1e-9
        for i in range(2):
            assert data[f"body.cluster[{i}].master", "linFrame:count"] == 200
            if zonal:
                assert data[f"bodyLink[{i}].rx.socket", "packetReceived:count"] == 200
    if case.startswith("DomainCut"):
        assert data["onboard.starA", "branchStateChanged:vector"] == [(0.805, 4)]
        assert not data["onboard.starB", "branchStateChanged:vector"]
    if case == "DomainOutage":
        assert data["onboard.gateway.host", "gatewayOutageDropped:count"] == 1
    if zonal:
        # Only the brake command uses these links. The socket records the
        # padded Ethernet payload (46 bytes) in the actuator's receive event.
        replicated = case in {"ZonalReplicated", "ZonalSurvivor"}
        for port in range(2 if replicated else 1):
            emitted = trace("outputStage", f"Platform Ethernet serial=1 payload={payload} port={port}$")
            assert emitted == sent, case
            socket = f"downlink[{port}].rx.socket"
            delivered = port == 1 or case not in {"ZonalCut", "ZonalSurvivor"}
            assert data[socket, "packetReceived:count"] == int(delivered), case
            expected = [(applied, 46)] if delivered else []
            assert data[socket, "packetReceived:vector(packetBytes)"] == expected, (case, port)
    return dict(case=case, layout=layout, step_ms=round(speeds[0][0] * 1000), incident_ms=round(incident * 1000),
                radio_ms=delta(incident, accepted), can_ms=delta(accepted, can_rx), uplink_ms=delta(can_rx, arrived),
                ecu_ms=delta(arrived, sent), gateway_ms=delta(sent, forwarded), egress_ms=delta(forwarded, applied),
                actuator_ms=delta(incident, applied), submission_ms=delta(incident, submitted),
                reaction_ms=delta(incident, response), min_speed_mps=round(min(v for _, v in speeds), 5),
                min_rear_spacing_m=round(gap, 4), min_front_spacing_m=round(front_gap, 4), stop_distance_m=distance,
                can_busy_pct=round(100 * busy / end, 5), cpu_busy_pct=round(100 * data[ecu, "ecuBusy:timeavg"], 5),
                cpu_misses=misses, preemptions=int(data[ecu, "ecuPreempted:count"]))


def check(rows):
    for layout in LAYOUTS:
        assert rows[layout]["reaction_ms"] == 190
        assert rows[layout + "Late"]["reaction_ms"] == (202 if layout == "Domain" else 102)
        assert 25 < rows[layout + "Stop"]["stop_distance_m"] < 26
        assert rows[layout + "Load"]["can_busy_pct"] > 55
        assert rows[layout + "Load"]["can_ms"] > rows[layout]["can_ms"]
    for load in LOADS:
        assert abs(rows[f"Can{load}"]["can_busy_pct"] - load) < 0.05
    for case, duration in (("Compute100us", 0.1), ("Distributed", 1), ("Compute5ms", 5), ("Compute10ms", 10)):
        assert rows[case]["ecu_ms"] == duration
    for step in STEPS:
        for suffix in ("", "Late"):
            row = rows[f"Step{step}ms{suffix}"]
            assert row["step_ms"] == step
            assert row["incident_ms"] == (898 if suffix else 810)
            assert step < row["reaction_ms"] - row["actuator_ms"] <= 2 * step
    assert rows["ZonalFd"]["can_ms"] < rows["Zonal"]["can_ms"]
    assert rows["ZonalFree"]["actuator_ms"] < rows["Zonal"]["actuator_ms"] < rows["ZonalGate"]["actuator_ms"]
    assert rows["ZonalPreempt"]["preemptions"] == 1 and rows["ZonalBlocked"]["preemptions"] == 0
    assert rows["ZonalBlocked"]["ecu_ms"] > rows["ZonalPreempt"]["ecu_ms"]
    assert rows["ZonalSurvivor"]["actuator_ms"] == rows["ZonalReplicated"]["actuator_ms"]
    assert rows["DomainCut"]["actuator_ms"] == rows["DomainDual"]["actuator_ms"]
    for case, service in (("Gateway100us", 0.1), ("Gateway500us", 0.5), ("Gateway1ms", 1), ("Gateway5ms", 5)):
        assert rows[case]["gateway_ms"] == service
        wait = rows[case]["actuator_ms"] - rows["Domain"]["actuator_ms"]
        assert abs(wait - (5 if service >= 1 else 0)) < 1e-8
    for case, period in (("Cycle2500us", 2.5), ("Gateway1ms", 5), ("Cycle10ms", 10)):
        assert abs(rows[case]["actuator_ms"] - rows["Domain"]["actuator_ms"] - period) < 1e-8


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", type=Path, help="Write the timing comparison figure using Matplotlib")
    parser.add_argument("--replay", type=Path, help="Write an interactive HTML replay of the 2 s, 100 ms step cases")
    args = campaign.arguments(parser, Path("results"), 2)
    folder = args.results
    cases = CASES + [f"Step{step}ms{suffix}" for step in STEPS for suffix in ("", "Late")]
    trials = {case: dict(config=case, seed_set=0) for case in cases}

    def original_files(case):
        return [f"{case}.log", f"results/{case}-#0.sca", f"results/{case}-#0.vec"]

    def files(case):
        return original_files(case) + [f"results/{case}-#0.vci"]

    with campaign.campaign(args, "architecture", trials, files, lambda key, item: simulate(folder, key),
                           lambda: experiments.inputs("architecture"), prepare=step_cases,
                           version_one_files=original_files) as outputs:
        analyze(folder, cases, args)
        outputs.extend(["summary.csv", "observations.csv"])
        outputs.extend(p.resolve() for p in (args.plot, args.replay) if p)


def analyze(folder, cases, args):
    runs, data = export(folder, cases)
    rows = {case: measure(folder, case, runs[case], data[case]) for case in cases}
    check(rows)
    with (folder / "summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows["Domain"].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows.values())
    print(f"Verified {len(rows)} runs. Measurements in {folder / 'summary.csv'}")
    if args.plot:
        from plot import plot
        plot(rows, args.plot)
    if args.replay:
        # Compare trajectories on the same SUMO sampling grid and duration.
        replay = HERE.parents[2] / "showcases/wireless/itsg5/replay/connected.py"
        selected = ["Domain", *(c for c in CASES if c != "Domain" and not c.endswith("Stop"))]
        subprocess.run([sys.executable, replay, "--vectors", folder / "results", args.replay,
                        *(folder / (c + ".log") for c in selected)], check=True)


if __name__ == "__main__":
    main()
