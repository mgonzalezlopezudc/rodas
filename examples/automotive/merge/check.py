#!/usr/bin/env python3
"""Compare matched two-vehicle merges and plot the measured approach speeds."""

import argparse
from bisect import bisect_right
from collections import defaultdict
from math import floor, isclose
import os
from pathlib import Path
import subprocess
import re

from rodas.automotive.cam_trace import held_fixes

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def measure(config, output, backend):
    name = output / config
    command = [
        "rodas", "--" + os.environ.get("RODAS_MODE", "debug"), "-u", "Cmdenv", "-c", config, "-r", "0",
        "--cmdenv-express-mode=false", "--cmdenv-event-banners=false",
        "--cmdenv-log-prefix=%t|%M|",
        "--*.ramp.cam.camPositionSampled.result-recording-modes=vector",
        "--*.ramp.cam.camGenerated.result-recording-modes=count,vector(packetBytes)",
        f'--*.sumoManager.backend="{backend}"', f"--result-dir={output}",
        f"--output-scalar-file={name}.sca", f"--output-vector-file={name}.vec",
    ]
    command.append("--**.cmdenv-log-level=detail" if config == "HeldPosition" else "--**.cam.cmdenv-log-level=info")
    with name.with_suffix(".log").open("w") as log:
        process = subprocess.run(command, cwd=HERE, stdout=log, stderr=subprocess.STDOUT, timeout=90)
    require(not process.returncode, f"Run {config} failed, see {name}.log")

    result = defaultdict(list)
    for line in name.with_suffix(".log").read_text().splitlines():
        match = re.match(r"([0-9.]+)\|CooperativeMerge\.(ramp|main)\.cam\|"
                         r"(Generated|Received) CAM treeId=(\d+) stationId=(\d+) generationDeltaTime=(\d+)", line)
        if match:
            time, vehicle, event, tree, station, mark = match.groups()
            result[vehicle, event + "CamField"].append((float(time), int(tree), int(station), int(mark)))
    vectors = {}
    for line in name.with_suffix(".vec").read_text().splitlines():
        fields = line.split()
        if fields[:1] == ["vector"] and fields[2].endswith((".advice", ".ramp.cam")):
            require(fields[-1] == "ETV", f"Unexpected vector format in {name}")
            vectors[fields[1]] = (fields[2].split(".")[1], fields[3].split(":")[0])
        elif fields and fields[0] in vectors:
            result[vectors[fields[0]]].append((float(fields[-2]), float(fields[-1])))
    for signal in ("mergeTarget", "mergeCamAge"):
        require(list(vectors.values()).count(("main", signal)) == 1, f"Missing or duplicate {signal} in {config}")
    parameters = {}
    for line in name.with_suffix(".sca").read_text().splitlines():
        fields = line.split()
        if fields[:2] == ["par", "CooperativeMerge.main.advice"]:
            parameters[fields[2]] = fields[3]
        if fields[:1] == ["scalar"] and fields[2] == "mergeCrossing:last":
            result[fields[1].split(".")[1], "crossing"] = float(fields[3])
        if fields[:1] == ["scalar"] and fields[1:3] == ["CooperativeMerge.main.cam", "camReceived:count"]:
            result["main", "camReceived"] = int(fields[3])
    for vehicle in ("main", "ramp"):
        require(0 < result[vehicle, "crossing"] <= 21, f"Missing {vehicle} crossing in {config}")
        require(result[vehicle, "mergeApproachSpeed"], f"Missing {vehicle} speed trace in {config}")
    if config in ("Stale", "WrongPeer"):
        check_rejection(config, result, parameters)
    print(f"{config:10s}  main {result['main', 'crossing']:.1f} s, ramp {result['ramp', 'crossing']:.1f} s, "
          f"{len(result['main', 'mergeCamAge'])} accepted CAMs, {len(result['main', 'mergeTarget'])} target events")
    return result


def check_rejection(config, result, parameters):
    stale = config == "Stale"
    peer = int(parameters["peerStationId"])
    limit = float(parameters["maxCamAge"].removesuffix("s"))
    require(parameters["cooperate"] == "true" and (peer, limit) == ((11, 1e-6) if stale else (12, 0.5)),
            f"Wrong rejection settings for {config}")
    # Once the mainline has crossed it ignores all reports. Only earlier
    # receptions can exercise the age or station filter.
    generated = {t for t, _ in result["ramp", "camGenerated"]}
    sent = {tree: (t, station, mark) for t, tree, station, mark in result["ramp", "GeneratedCamField"]}
    arrivals = result["main", "ReceivedCamField"]
    require(len(arrivals) == result["main", "camReceived"], f"{config} CAM count mismatch")
    approach = [row for row in arrivals if row[0] < result["main", "crossing"]]
    require(approach, f"No approach CAM in {config}")
    for received, tree, station, mark in approach:
        require(tree in sent, f"Unknown CAM in {config}")
        time, source, timestamp = sent[tree]
        generation_ms = floor(time * 1000)
        require(time in generated and time < received and station == source == 11 and
                mark == timestamp == (64000 + generation_ms) % 65536, f"Unmatched ramp CAM in {config}")
        expired = generation_ms / 1000 + limit <= received
        require(expired == stale and (station == peer) == stale, f"Wrong CAM rejection condition in {config}")
    require(not result["main", "mergeTarget"] and not result["main", "mergeCamAge"],
            f"{config} accepted a peer report")


def plot(results, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, panels = plt.subplots(1, 3, figsize=(13, 4), sharey=True, layout="constrained")
    for panel, config, title in zip(panels, ("Control", "ShortGap", "Cooperate"),
                                    ("A   SUMO control", "B   4 s target gap", "C   8 s target gap")):
        panel.set_title(title, loc="left", weight="bold")
        panel.set(xlim=(0, 21), ylim=(0, 17), xlabel="Simulation time (s)")
        panel.grid(axis="y", alpha=0.25)
        for vehicle, label, colour in (("main", "Mainline", "#006b83"), ("ramp", "Ramp", "#b24619")):
            samples = results[config][vehicle, "mergeApproachSpeed"]
            crossing = results[config][vehicle, "crossing"]
            times, speeds = zip(*samples)
            panel.step(times, speeds, where="post", label=f"{label} crosses at {crossing:.1f} s",
                       linestyle="-" if vehicle == "main" else "--", color=colour, linewidth=2)
            panel.axvline(crossing, linewidth=1.2, linestyle=":", color=colour)
        panel.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=False)
    panels[0].set_ylabel("Approach speed (m/s)")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def check_cam_timestamps(result, fixes=None):
    # The only peer is the ramp vehicle. In free space each CAM reaches
    # the mainline before the next generation check (100 ms later).
    generated = [t for t, _ in result["ramp", "camGenerated"]]
    samples = dict(result["ramp", "camPositionSampled"])
    sent = result["ramp", "GeneratedCamField"]
    received_fields = result["main", "ReceivedCamField"]
    by_tree = {tree: (time, station, mark) for time, tree, station, mark in sent}
    require(len(by_tree) == len(sent) and sent, "Missing or duplicate generated CAM identities")
    observations = {time: (tree, station, mark) for time, tree, station, mark in received_fields}
    require(len(observations) == len(received_fields), "Duplicate received CAM time")
    marks = []
    acquisitions = []
    for received, age in result["main", "mergeCamAge"]:
        index = bisect_right(generated, received) - 1
        require(index >= 0 and received - generated[index] < 0.1, "Missing matching ramp CAM")
        fix_ms = floor(generated[index] * 1000) if fixes is None else fixes[generated[index]]
        require(isclose(received - age, fix_ms / 1000, abs_tol=1e-9, rel_tol=0),
                f"CAM age disagrees with sender at {received} s")
        require(received in observations, f"Missing decoded CAM field at {received} s")
        tree, station, mark = observations[received]
        require(tree in by_tree and station == 11, "Missing ramp CAM identity")
        sent_time, sent_station, sent_mark = by_tree[tree]
        require(isclose(sent_time, generated[index], abs_tol=1e-12, rel_tol=0) and sent_station == station,
                "CAM field does not match the generation event")
        require(samples.get(sent_time) == 64000 + fix_ms, "Missing or incorrect CAM position timestamp")
        require(mark == sent_mark == samples[sent_time] % 65536,
                f"Incorrect transmitted or decoded CAM generationDeltaTime at {received} s")
        marks.append(mark)
        acquisitions.append(fix_ms / 1000)
    require(any(a > b for a, b in zip(marks, marks[1:])), "CAM timestamp wrap not exercised")
    return acquisitions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--backend", choices=("embedded", "traci"), default="embedded")
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    results = {config: measure(config, args.output.resolve(), args.backend)
               for config in ("Control", "Cooperate", "ShortGap", "Stale", "WrongPeer", "Expire", "HeldPosition")}
    base, coop = results["Control"], results["Cooperate"]
    require(base["main", "crossing"] < base["ramp", "crossing"], "Mainline did not merge first in control")
    require(coop["main", "crossing"] > coop["ramp", "crossing"], "Yielding failed to reverse merge order")
    short = results["ShortGap"]
    require(short["ramp", "crossing"] > short["main", "crossing"] > base["main", "crossing"],
            "The short target gap no longer reproduces the unsuccessful yield")
    require(not base["main", "mergeTarget"] and base["main", "mergeCamAge"], "Control must hear and ignore CAMs")
    targets = coop["main", "mergeTarget"]
    crossing = coop["ramp", "crossing"]
    require(any(t < crossing and speed > 0 for t, speed in targets) and
            targets[-1][0] >= crossing and targets[-1][1] == -1,
            "Expected a positive target before the ramp crossing and withdrawal afterward")
    for config in ("Stale", "WrongPeer"):
        rejected = results[config]
        for car in ("main", "ramp"):
            for metric in ("crossing", "mergeApproachSpeed"):
                require(rejected[car, metric] == base[car, metric], f"{config} changed {car} {metric}")
    for config in ("Expire", "HeldPosition"):
        timed = results[config]
        first, withdrawal = timed["main", "mergeTarget"][:2]
        received, _ = timed["main", "mergeCamAge"][0]
        fixes = None
        if config == "HeldPosition":
            trace = (args.output / "HeldPosition.log").read_text()
            fixes = held_fixes(trace, "CooperativeMerge.ramp", "CooperativeMerge.main", 64000)
        acquired = check_cam_timestamps(timed, fixes)[0]
        require(first[0] == received and first[1] > 0 and withdrawal[1] == -1 and
                abs(withdrawal[0] - (acquired + 0.180)) < 1e-9, f"Withdrawal did not follow position fix in {config}")
    check_cam_timestamps(coop)
    if args.plot:
        plot(results, args.plot)


if __name__ == "__main__":
    main()
