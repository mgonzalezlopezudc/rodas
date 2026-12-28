#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the automotive comparisons and build portable, self-contained players."""

import argparse
import csv
import json
import runpy
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUTOMOTIVE = HERE.parent
OUTPUT = AUTOMOTIVE.parents[1] / "out"
# Horizon in seconds and capture point in the corresponding INI file.
STUDIES = {"roadworks": (10, "sign.pcapng"), "merge": (21, "ramp.pcapng"),
           "trailer": (0.5, "reconnect.pcap")}


def simulate(study, case, folder):
    folder.mkdir(parents=True)
    with (folder / "run.log").open("w") as log:
        subprocess.run(["rodas", "--release", "-u", "Cmdenv", "-c", case, "-r", "0",
                        f"--result-dir={folder}"], cwd=AUTOMOTIVE / study,
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    vec, = folder.glob("*.vec")
    subprocess.run(["opp_scavetool", "export", "-F", "CSV-R", "-o", folder / "vectors.csv", vec],
                   check=True, stdout=subprocess.DEVNULL)


def read_run(study, case, folder):
    log = (folder / "run.log").read_text()
    sca, = folder.glob("*.sca")
    metadata = sca.read_text().splitlines()
    run_id, = [line[4:] for line in metadata if line.startswith("run ")]
    horizon, _ = STUDIES[study]
    if (f"Simulation time limit reached -- at t={horizon}s," not in log
            or f"Assigned runID={run_id}" not in log or f"attr configname {case}" not in metadata
            or "attr runnumber 0" not in metadata or "attr seedset 0" not in metadata):
        raise ValueError(f"Unexpected run or termination in {folder}")
    vectors = {}
    with (folder / "vectors.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["type"] != "vector":
                continue
            key = row["module"], row["name"].split(":")[0]
            if row["run"] != run_id or key in vectors:
                raise ValueError(f"Ambiguous vector {key} in {folder}")
            vectors[key] = list(zip(map(float, row["vectime"].split()),
                                    map(float, row["vecvalue"].split()), strict=True))
    return vectors


def build(study, results, reuse):
    directory = AUTOMOTIVE / study
    extractor = runpy.run_path(str(directory / "extract.py"))
    horizon, capture = STUDIES[study]
    runs = []
    for case in extractor["CASES"]:
        folder = results / study / case
        print(f"{study} / {case}   {folder}", flush=True)
        if not reuse:
            simulate(study, case, folder)
        runs.append(extractor["extract"](case, read_run(study, case, folder), folder))
        shutil.copyfile(folder / capture, directory / "doc/media" / f"{case}-{capture}")

    # The same fragment works inside Sphinx's raw directive and as an offline file.
    player = (HERE / "player.html").read_text()
    data = json.dumps(runs, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    player = player.replace("/* drawing */", (HERE / "drawing.js").read_text())
    player = player.replace("/* scene */", (directory / "scene.js").read_text())
    player = player.replace("/* controls */", (HERE / "player.js").read_text())
    player = player.replace("@RUNS@", data).replace("@DURATION@", str(horizon))
    (directory / "doc" / f"{study}.html").write_text(player)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", nargs="?", choices=[*STUDIES, "all"], default="all")
    parser.add_argument("--reuse", type=Path, help="rebuild from a previous output directory")
    args = parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)
    results = args.reuse.resolve() if args.reuse else Path(tempfile.mkdtemp(dir=OUTPUT, prefix="replays-"))
    print(results, flush=True)
    for study in STUDIES if args.study == "all" else [args.study]:
        build(study, results, args.reuse is not None)


if __name__ == "__main__":
    main()
