# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the single-warning comparisons and keep the raw radio and SUMO records."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CASES = ("Control", "ItsG5Only", "NrEdge", "NrMec", "NrCloud", "NrCongested", "NrHandover", "Hybrid",
         "HybridOneWay", "HybridNrOutage", "Adaptive", "AdaptiveBlocked", "AdaptiveOneWay", "Pc5")
METRICS = ("brakeEngaged", "hazardSent", "hazardAtRelay", "hazardRelayed", "hazardReceived",
           "denmReceived", "brakeCommand", "brakeApplied", "servingCell", "mirrorSelected",
           "peerSilence", "cellularAccepted", "transmissionSlot")


def configure_sumo(folder, original):
    # Keep one set of SUMO outputs per replication, even for simultaneous runs.
    tree = ET.parse(original)
    for entry in tree.findall("input/*"):
        entry.set("value", str((original.parent / entry.attrib["value"]).resolve()))
    output = ET.SubElement(tree.getroot(), "output")
    for option, name in (("fcd-output", "positions.xml"), ("collision-output", "collisions.xml")):
        ET.SubElement(output, option, value=str(folder / name))
    path = folder / "cars.sumocfg"
    tree.write(path)
    return path


def road_metrics(folder):
    # All cars travel east on the same straight lane. SUMO reports front bumpers.
    spacings = []
    for step in ET.parse(folder / "positions.xml").findall("timestep"):
        x = {car.attrib["id"]: float(car.attrib["x"]) for car in step.findall("vehicle")}
        if "middle" in x and "rear" in x:
            spacings.append(x["middle"] - x["rear"])
    collisions = ET.parse(folder / "collisions.xml").findall("collision")
    return dict(min_middle_rear_spacing_m=round(min(spacings), 3),
                collisions=len(collisions),
                first_collider_speed_mps=collisions[0].attrib["colliderSpeed"] if collisions else None)


def simulate(case, seed, folder, options=(), metrics=METRICS,
             sumo=ROOT / "examples/automotive/connected/cars.sumocfg"):
    folder.mkdir()
    config = configure_sumo(folder, sumo)
    log = folder / "run.log"
    command = [ROOT / "bin/rodas", "--release", "--simu5g", "-u", "Cmdenv", "-c", case, "-r", "0",
               f"--seed-set={seed}", f"--result-dir={folder}", f'--*.sumoManager.sumoConfiguration="{config}"', *options]
    with log.open("w") as stream:
        result = subprocess.run(command, cwd=HERE, stdout=stream, stderr=subprocess.STDOUT)
    trace = log.read_text()
    if result.returncode or "Simulation time limit reached" not in trace:
        raise RuntimeError(f"Run failed, see {log}")
    query = "type =~ vector AND (" + " OR ".join(f'name =~ "{name}:vector*"' for name in metrics) + ")"
    output = folder / "events.csv"
    subprocess.run(["opp_scavetool", "export", "-F", "CSV-R", "-f", query,
                    "-o", output, folder / f"{case}-#0.vec"], check=True)
    records = {}
    with output.open() as stream:
        for row in csv.DictReader(stream):
            if row["type"] != "vector":
                continue
            if f"Assigned runID={row['run']}\n" not in trace:
                raise ValueError(f"Unexpected run in {output}")
            key = row["module"].removeprefix("CellularBraking."), row["name"].split(":")[0]
            if key in records:
                raise ValueError(f"Ambiguous {key} in {output}")
            records[key] = list(zip(map(float, row["vectime"].split()),
                                    map(float, row["vecvalue"].split()), strict=True))

    return records


def measure(case, seed, folder, deadline):
    records = simulate(case, seed, folder)

    def first(module, metric):
        samples = records[module, metric]
        return samples[0][0] if samples else None

    def ms(start, end):
        return None if start is None or end is None else round((end - start) * 1000, 6)

    onset = records["front.brake", "brakeEngaged"][0][0]
    accepted = records["rear.denm", "denmReceived"]
    arrival = first("rear.denm", "denmReceived")
    command_time = first("onboard.source.app[0]", "brakeCommand")
    applied = first("onboard.peer[1].host", "brakeApplied")
    uplink = downlink = processing = None
    if case not in ("Control", "ItsG5Only", "Pc5"):
        relay = "mecHost.independentMecApp[0]" if case == "NrMec" else "server.app[0]"
        ingress = first(relay, "hazardAtRelay")
        egress = first(relay, "hazardRelayed")
        uplink = ms(first("ue[0].app[0]", "hazardSent"), ingress)
        processing = ms(ingress, egress)
        downlink = ms(egress, first("ue[1].app[0]", "hazardReceived"))
    cells = records["ue[0].cellularNic.rrc.nrConnectionControl", "servingCell"]
    return dict(case=case, seed=seed, lead_cells=" ".join(f"{cell:g}@{t:g}s" for t, cell in cells),
                uplink_to_relay_ms=uplink, processing_ms=processing, relay_to_rear_ms=downlink,
                accepted=len(accepted), acceptance_ms=ms(onset, arrival), command_ms=ms(onset, command_time),
                actuation_ms=ms(onset, applied), deadline_ms=deadline,
                missed=None if case == "Control" else arrival is None or arrival - onset > deadline / 1000,
                **road_metrics(folder))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", choices=CASES, nargs="+", default=CASES)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0])
    parser.add_argument("--deadline-ms", type=float, default=50)
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    if args.jobs < 1 or len(set(args.seeds)) != len(args.seeds) or len(set(args.cases)) != len(args.cases):
        parser.error("Choose a positive job count and unique seeds and cases")
    late_brake = any(case.startswith("Adaptive") or case == "HybridOneWay" for case in args.cases)
    window = 1790 if late_brake else 2190
    if not 0 < args.deadline_ms <= window:
        parser.error(f"Choose a positive deadline within the shortest {window} ms observation window")
    parent = ROOT / "out"
    parent.mkdir(exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="cellular-", dir=parent))
    print(directory, flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        jobs = [pool.submit(measure, case, seed, directory / f"{case}-{seed}", args.deadline_ms)
                for seed in args.seeds for case in args.cases]
        rows = [job.result() for job in jobs]
    with (directory / "summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for case in args.cases:
        if case == "Control":
            continue
        runs = [row for row in rows if row["case"] == case]
        delivered = sum(row["accepted"] > 0 for row in runs)
        missed = sum(row["missed"] for row in runs)
        print(f"{case} delivered {delivered}/{len(runs)}, missed deadline {missed}/{len(runs)}")


if __name__ == "__main__":
    main()
