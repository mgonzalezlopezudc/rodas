# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run matched fleet scenarios and retain the exact inputs and radio events."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from traffic import prepare, ROADS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PATHS = ("G5", "Uu", "MEC", "PC5")
SIZES = (10, 50, 100, 250, 500)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def simulate(folder, technology, scenario, count, seed, periods, recording=()):
    target = folder / technology
    target.mkdir()
    horizon = 800 + periods * 100
    out = target / "events.csv"
    command = [str(ROOT / "bin/rodas"), "--release", "--simu5g", "-u", "Cmdenv",
               "-c", technology, "-r", "0", f"--seed-set={seed}", f"--result-dir={target}",
               f"--sim-time-limit={horizon}ms", *recording, "--**.vector-recording=false"]
    owner = "pool" if technology == "PC5" else "trace"
    command += [f'--*.{owner}.trafficFile="{folder / "traffic.csv"}"', f'--*.{owner}.outputFile="{out}"']
    if technology == "PC5":
        command += [f'--*.pool.environment="{scenario}"', f"--*.pool.seed={seed}",
                    f'--*.pool.mobilityFile="{folder / "mobility.csv"}"']
    else:
        command += [f'--**.mobility.traceFile="{folder / "motion.txt"}"']
        if technology == "G5":
            command += [f"--*.cars={count}"]
        else:
            command += ["-f", "cellular.ini"]
            if count > 253:
                command += ['--*.configurator.config=xmldoc("fleet.xml")']
            length = ROADS[scenario][0]
            y = length + 50 if scenario == "urban" else 150
            x = length if scenario == "urban" else length / 2
            command += [f"--*.numUe={count}", f"--*.gnb1.mobility.initialX={x/2}m",
                        f"--*.gnb2.mobility.initialX={1.5*x}m", f"--*.gnb*.mobility.initialY={y}m"]
    log = target / "run.log"
    (target / "command.json").write_text(json.dumps(command, indent=2))
    with log.open("w") as stream:
        result = subprocess.run(command, cwd=HERE, stdout=stream, stderr=subprocess.STDOUT)
    text = log.read_text()
    run = re.search(r"Assigned runID=(\S+)", text)
    end = re.search(r"Simulation time limit reached -- at t=([.0-9]+)s", text)
    if (result.returncode or not run or not run[1].startswith(technology + "-0-") or
            not end or abs(float(end[1]) * 1000 - horizon) > 1e-6 or not out.is_file()):
        raise RuntimeError(f"Incomplete run, inspect {log}")
    return run[1]


def library_state(paths):
    # A long run may span another build in this checkout. Reject mixed binaries.
    state = {}
    for path in paths:
        info = path.stat()
        state[path] = info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns
    return state


def trial(root, scenario, count, seed, periods, paths, initial_state):
    folder = root / f"{scenario}-{count}-{seed}"
    prepare(folder, scenario, count, seed, periods)
    files = ("traffic.csv", "mobility.csv", "motion.txt", "collisions.xml")
    meta = dict(scenario=scenario, cars=count, seed=seed, periods=periods,
                inputs={f: digest(folder / f) for f in files}, runs={})
    for path in paths:
        if library_state(initial_state) != initial_state:
            raise RuntimeError("Library changed before launch. Repeat with an isolated build.")
        run = simulate(folder, path, scenario, count, seed, periods)
        if library_state(initial_state) != initial_state:
            raise RuntimeError(f"Library changed during {folder}. Repeat with an isolated build.")
        meta["runs"][path] = dict(id=run, sha256=digest(folder / path / "events.csv"))
        print(folder.name, path, run, flush=True)
    (folder / "trial.json").write_text(json.dumps(meta, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--periods", type=int, default=4)
    parser.add_argument("--sizes", type=int, choices=SIZES, nargs="+", default=SIZES)
    parser.add_argument("--roads", choices=ROADS, nargs="+", default=list(ROADS))
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--paths", choices=PATHS, nargs="+", default=PATHS)
    args = parser.parse_args()
    if args.jobs < 1 or args.periods < 1 or min(args.seeds) < 0:
        parser.error("Choose positive jobs and periods and nonnegative seeds")
    if any(len(set(xs)) != len(xs) for xs in (args.sizes, args.roads, args.seeds, args.paths)):
        parser.error("Specify each factor level once")
    (ROOT / "out").mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=ROOT / "out", prefix="fleet-"))
    print(root, flush=True)
    scenarios = [(road, n, seed) for n in sorted(args.sizes, reverse=True)
                 for road in args.roads for seed in args.seeds]
    lib = Path(subprocess.check_output([ROOT / "bin/rodas", "--release", "--print-library"], text=True).strip())
    libraries = [lib, HERE.parents[1] / "src" / (lib.stem + "_5G.so"),
                 Path(os.environ["INET_ROOT"]) / "src/libINET.so",
                 Path(os.environ.get("SIMU5G_ROOT", ROOT.parent / "Simu5G")) / "src/libsimu5g.so"]
    initial_state = library_state(libraries)
    manifest = dict(args=vars(args), cases=scenarios, libraries={str(f): digest(f) for f in libraries},
                    sumo=subprocess.check_output(["sumo", "--version"], text=True).splitlines()[0])
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2))
    with ThreadPoolExecutor(args.jobs) as pool:
        jobs = [pool.submit(trial, root, *case, args.periods, args.paths, initial_state) for case in scenarios]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()
