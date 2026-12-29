# SPDX-License-Identifier: LGPL-3.0-or-later
"""Repeat one matched trial with channel measurements enabled."""
import csv
from statistics import mean
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from campaign import ROOT, digest, simulate


def record(source):
    meta = json.loads((source / "trial.json").read_text())
    target = Path(tempfile.mkdtemp(dir=ROOT / "out", prefix="usage-"))
    print(target, flush=True)
    for file in ("motion.txt", "traffic.csv"):
        shutil.copyfile(source / file, target / file)
    for path in ("G5", "Uu", "MEC"):
        options = ["--**.avgServedBlocks*.vector-recording=true"]
        if path == "G5":
            options = ["--**.localChannelBusyRatio.statistic-recording=true",
                       "--**.localChannelBusyRatio*.vector-recording=true",
                       "--**.channelBusyPercentage.statistic-recording=true",
                       "--**.channelBusyPercentage*.vector-recording=true"]
        run = simulate(target, path, meta["scenario"], meta["cars"], meta["seed"], meta["periods"], options)
        folder = target / path
        if digest(folder / "events.csv") != meta["runs"][path]["sha256"]:
            raise ValueError(f"{run} changed the event sequence")
        subprocess.run(["opp_scavetool", "export", "-F", "CSV-R", "-f", "type =~ vector AND (name =~ avgServedBlocks* OR name =~ localChannelBusyRatio* OR name =~ channelBusyPercentage*)",
                        "-o", folder / "usage.csv", folder / f"{path}-#0.vec"], check=True)
    return target


def summarize(target, periods):
    records = []
    for path in ("G5", "Uu", "MEC"):
        with (target / path / "usage.csv").open() as stream:
            for row in csv.DictReader(stream):
                if row["type"] != "vector":
                    continue
                name = row["name"].split(":")[0]
                times = map(float, row["vectime"].split())
                values = map(float, row["vecvalue"].split())
                samples = [v for t, v in zip(times, values, strict=True) if .5 < t <= .5 + periods/10]
                if len(samples) != periods * (1 if path == "G5" else 100):
                    raise ValueError(f"Incomplete {name} series for {row['module']}")
                capacity = {"localChannelBusyRatio": 1, "channelBusyPercentage": 100,
                            "avgServedBlocksUl": 50, "avgServedBlocksDl": 50}[name]
                records.append((row["run"], row["module"], name, len(samples), mean(samples)*100/capacity))
    with (target / "usage.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("run", "module", "measure", "samples", "percent"))
        writer.writerows(records)
    for path, name in sorted(set((r[0].split("-")[0], r[2]) for r in records)):
        print(path, name, mean(r[4] for r in records if r[2] == name and r[0].startswith(path + "-")))


if __name__ == "__main__":
    source = Path(sys.argv[1])
    summarize(record(source), json.loads((source / "trial.json").read_text())["periods"])
