# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run matched fleet scenarios and retain the exact inputs and radio events."""

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import snapshot
from snapshot import digest, write_json
from traffic import prepare, ROADS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PATHS = ("G5", "Uu", "MEC", "PC5")
SIZES = (10, 50, 100, 250, 500)


def simulate(folder, technology, scenario, count, seed, periods, recording=(), *, runtime=ROOT, lock=None):
    target = folder / technology
    target.mkdir()
    horizon = 800 + periods * 100
    out = target / "events.csv"
    command = [str(runtime / "bin/rodas"), "--release", "--simu5g", "-u", "Cmdenv",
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
    env = None
    if runtime != ROOT:
        # The adapter's RUNPATH names the original checkout. Resolve its
        # libRODAS dependency to the same private file the launcher loads.
        env = os.environ.copy()
        env["LD_LIBRARY_PATH"] = os.pathsep.join(filter(None, (str(runtime / "src"), env.get("LD_LIBRARY_PATH"))))
    with log.open("w") as stream:
        # If the runner is killed, keep the directory locked until Cmdenv exits.
        result = subprocess.run(command, cwd=runtime / HERE.relative_to(ROOT),
                                env=env, stdout=stream, stderr=subprocess.STDOUT,
                                pass_fds=(lock,) if lock is not None else ())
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


def trial(root, scenario, count, seed, periods, paths, initial_state, runtime, plan, lock):
    folder = root / f"{scenario}-{count}-{seed}"
    case = dict(scenario=scenario, cars=count, seed=seed, periods=periods)
    meta = None
    if plan:
        case["plan"] = plan
        meta = snapshot.checkpoint(folder, case)
    if meta is None:
        prepare(folder, scenario, count, seed, periods)
        meta = dict(**case, inputs=snapshot.inputs(folder), runs={})
        if plan:
            write_json(folder / "trial.json", meta)
    for path in paths:
        target = folder / path
        if plan:
            saved = meta["runs"].get(path)
            if snapshot.reusable(target, saved):
                print(folder.name, path, saved["id"], "reused", flush=True)
                continue
            snapshot.archive(target)
        if library_state(initial_state) != initial_state:
            raise RuntimeError("Library changed before launch. Repeat with an isolated build.")
        run = simulate(folder, path, scenario, count, seed, periods, runtime=runtime, lock=lock)
        if library_state(initial_state) != initial_state:
            raise RuntimeError(f"Library changed during {folder}. Repeat with an isolated build.")
        if plan:
            meta["runs"][path] = snapshot.receipt(target, run)
            write_json(folder / "trial.json", meta)
        else:
            meta["runs"][path] = dict(id=run, sha256=digest(target / "events.csv"))
        print(folder.name, path, run, flush=True)
    if not plan:
        write_json(folder / "trial.json", meta)


def parameters(args, parser):
    previous = None
    if args.resume:
        try:
            previous = json.loads((args.resume / "manifest.json").read_text())
        except (OSError, ValueError) as error:
            parser.error(f"Cannot read campaign manifest: {error}")
        if not isinstance(previous, dict) or "runtime" not in previous:
            parser.error("Only campaigns started with --isolate can resume")
        if previous.get("plan") != snapshot.plan_id(previous):
            parser.error("Campaign manifest changed. Start a new isolated campaign.")
    defaults = dict(periods=4, sizes=list(SIZES), roads=list(ROADS), seeds=[1, 2, 3], paths=list(PATHS))
    for key, default in defaults.items():
        if getattr(args, key) is None:
            setattr(args, key, previous["args"][key] if previous else default)
        elif previous and getattr(args, key) != previous["args"][key]:
            parser.error(f"Cannot change --{key} on resume")
    if (args.jobs < 1 or args.periods < 1 or args.progress < 0
            or any(type(seed) is not int or seed < 0 for seed in args.seeds)
            or not set(args.paths) <= set(PATHS) or not set(args.roads) <= set(ROADS)
            or not set(args.sizes) <= set(SIZES)):
        parser.error("Invalid campaign parameters")
    if any(not xs or len(set(xs)) != len(xs) for xs in (args.sizes, args.roads, args.seeds, args.paths)):
        parser.error("Specify each factor level once")
    design = dict(jobs=args.jobs, **{key: getattr(args, key) for key in defaults})
    if previous:
        design["jobs"] = previous["args"]["jobs"]  # Worker count can change on resume.
    return design, previous


def run(root, args, design, previous, lock):
    scenarios = [[road, n, seed] for n in sorted(args.sizes, reverse=True)
                 for road in args.roads for seed in args.seeds]
    inet = Path(os.environ["INET_ROOT"]).resolve()
    simu = Path(os.environ.get("SIMU5G_ROOT", ROOT.parent / "Simu5G")).resolve()
    lib = Path(subprocess.check_output([ROOT / "bin/rodas", "--release", "--print-library"], text=True).strip())
    local = [lib, HERE.parents[1] / "src" / (lib.stem + "_5G.so")]
    runtime = ROOT
    if args.isolate or previous:
        runtime = root / ".runtime"
        # The private launcher has a different sibling directory.
        os.environ["SIMU5G_ROOT"] = str(simu)
        if not previous:
            before = library_state(local)
            snapshot.freeze(ROOT, runtime, local)
            if library_state(local) != before:
                raise RuntimeError("Libraries changed during the snapshot. Start a fresh campaign.")
    running = [runtime / f.relative_to(ROOT) for f in local]
    external = [inet / "src/libINET.so", simu / "src/libsimu5g.so"]
    initial_state = library_state(running + external)
    libraries = {str(f): digest(actual) for f, actual in zip(local + external, running + external)}
    manifest = dict(args=design, cases=scenarios, libraries=libraries,
                    sumo=subprocess.check_output(["sumo", "--version"], text=True).splitlines()[0])
    plan = None
    if runtime != ROOT:
        manifest["runtime"] = snapshot.identity(runtime, inet, simu)
        manifest["plan"] = plan = snapshot.plan_id(manifest)
    if previous:
        if manifest != previous:
            raise SystemExit("Campaign inputs or design changed. Start a new isolated campaign.")
    else:
        write_json(root / "manifest.json", manifest)
    with ThreadPoolExecutor(args.jobs) as pool:
        pending = {pool.submit(trial, root, *case, args.periods, args.paths, initial_state,
                               runtime, plan, lock) for case in scenarios}
        try:
            while pending:
                done, pending = wait(pending, timeout=args.progress or None, return_when=FIRST_COMPLETED)
                if not done:
                    print(f"{len(pending)} of {len(scenarios)} fleet cases still pending", file=sys.stderr, flush=True)
                for job in done:
                    job.result()
        finally:
            for job in pending:
                job.cancel()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--periods", type=int)
    parser.add_argument("--sizes", type=int, choices=SIZES, nargs="+")
    parser.add_argument("--roads", choices=ROADS, nargs="+")
    parser.add_argument("--seeds", type=int, nargs="+")
    parser.add_argument("--paths", choices=PATHS, nargs="+")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--isolate", action="store_true", help="Snapshot RODAS and checkpoint each path")
    mode.add_argument("--resume", type=Path, help="Continue a matching isolated campaign directory")
    parser.add_argument("--progress", type=int, default=0, metavar="SECONDS",
                        help="Report outstanding cases on stderr during long waits")
    args = parser.parse_args()
    design, previous = parameters(args, parser)
    if args.resume:
        root = args.resume.resolve()
    else:
        (ROOT / "out").mkdir(exist_ok=True)
        root = Path(tempfile.mkdtemp(dir=ROOT / "out", prefix="fleet-"))
    if not (args.isolate or previous):
        print(root, flush=True)
        run(root, args, design, previous, None)
        return
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error(f"Campaign already running at {root}")
        print(root, flush=True)
        run(root, args, design, previous, fd)
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
