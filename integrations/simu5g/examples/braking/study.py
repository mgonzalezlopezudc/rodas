# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the matched update experiment described in study.md."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import groupby
import json
from math import ceil
from pathlib import Path
from statistics import mean
import tempfile
import xml.etree.ElementTree as ET

from compare import ROOT, road_metrics, simulate

CASES = ("ItsG5Only", "NrEdge", "NrMec", "Hybrid", "Adaptive", "Pc5")
POWER = {"normal": (), "blocked": ("--**.wlan.radio.transmitter.power=1pW",),
         "one-way": ("--*.front.wlan.radio.transmitter.power=1pW",)}
METRICS = ("offered", "accepted", "hazardSent", "brakeApplied", "localChannelBusyRatio",
           "avgServedBlocksDl", "avgServedBlocksUl", "transmissionSlot")


def braking_travel(folder, applied):
    if not applied:
        return None, None
    samples = [(float(car.get("x")), float(car.get("speed"))) for step in ET.parse(folder / "positions.xml").findall("timestep")
               if float(step.get("time")) >= applied[0][0]
               for car in step.findall("vehicle[@id='rear']")]
    if not samples:
        return None, True
    for x, speed in samples:
        if speed == 0:
            return round(x - samples[0][0], 3), False
    return round(samples[-1][0] - samples[0][0], 3), True


def measure(directory, condition, case, seed, sustained):
    folder = directory / f"{condition}-{case}-{seed}"
    options = ["--*.updateStream=true", "--*.front.brake.brakeTime=1210ms", *POWER[condition]]
    horizon = 6 if sustained else 3
    if sustained:
        options += ["--sim-time-limit=6s", "--*.onboard.peer[1].host.holdTime=5s"]
    for metric in METRICS:
        options.append(f"--**.{metric}:vector*.vector-recording=true")
    options.append("--**.vector-recording=false")
    data = simulate(case, seed, folder, options, METRICS)
    sent = [v for _, v in data["stream", "offered"]]
    received = data["stream", "accepted"]
    arrivals = {v: t for t, v in received}
    if (len(set(sent)) != 10 or len(sent) != 10 or len(received) != len(arrivals)
            or not arrivals.keys() <= set(sent) or list(arrivals) != sorted(arrivals)):
        raise ValueError(f"Unexpected warning sequence in {folder}")
    delays = [round(1000 * (arrivals[v] - v), 6) if v in arrivals else None for v in sent]
    latencies = sorted(d for d in delays if d is not None)
    if latencies and latencies[0] < 0:
        raise ValueError(f"Negative latency in {folder}")
    missing = (d is None for d in delays)
    burst = max((len(list(group)) for lost, group in groupby(missing) if lost), default=0)
    # Between receptions, age increases linearly from the delivery latency.
    first = received[0][0] if received else horizon
    area = sum((end - t) * ((t + end) / 2 - version)
               for (t, version), (end, _) in zip(received, received[1:] + [(horizon, None)]))
    travel, censored = braking_travel(folder, data["onboard.peer[1].host", "brakeApplied"])

    def average(module, metric):
        values = [v for _, v in data[module, metric]]
        return mean(values) if values else None

    return dict(condition=condition, case=case, seed=seed, offered=len(sent), accepted=len(received),
                pdr=len(received) / len(sent), timely=sum(d <= 50 for d in latencies) / len(sent),
                longest_loss=burst, first_uninformed_ms=1000 * (first - sent[0]),
                age_ms=1000 * area / (horizon - first) if received else None,
                p50_ms=latencies[ceil(.5 * len(latencies)) - 1] if latencies else None,
                p95_ms=latencies[ceil(.95 * len(latencies)) - 1] if latencies else None,
                delays_ms=json.dumps(delays), nr_sent=len(data.get(("ue[0].app[0]", "hazardSent"), [])),
                g5_busy=average("front.wlan.localBusyRatio", "localChannelBusyRatio"),
                ul_blocks=average("gnb1.cellularNic.mac", "avgServedBlocksUl"),
                dl_blocks=average("gnb1.cellularNic.mac", "avgServedBlocksDl"),
                pc5_slots=len(data["pool", "transmissionSlot"]) if case == "Pc5" else None,
                braking_travel_m=travel, censored=censored, **road_metrics(folder))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(4)))
    parser.add_argument("--sustained-stop", action="store_true",
                        help="Measure the nominal paths with a 5 s actuator hold over a 6 s run")
    args = parser.parse_args()
    if args.jobs < 1 or len(set(args.seeds)) != len(args.seeds):
        parser.error("Choose a positive job count and unique seeds")
    parent = ROOT / "out"
    parent.mkdir(exist_ok=True)
    prefix = "sustained-stop-" if args.sustained_stop else "warning-study-"
    conditions = ("normal",) if args.sustained_stop else POWER
    directory = Path(tempfile.mkdtemp(prefix=prefix, dir=parent))
    print(directory, flush=True)
    with ThreadPoolExecutor(args.jobs) as pool, (directory / "runs.csv").open("w", newline="") as stream:
        jobs = [pool.submit(measure, directory, condition, case, seed, args.sustained_stop)
                for seed in args.seeds for condition in conditions for case in CASES]
        for index, job in enumerate(jobs):
            row = job.result()
            if index == 0:
                writer = csv.DictWriter(stream, fieldnames=row)
                writer.writeheader()
            writer.writerow(row)
            stream.flush()


if __name__ == "__main__":
    main()
