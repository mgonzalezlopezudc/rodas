"""Schedule independent invocations of tests/run-test with bounded concurrency."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time


def longest_first(files, history):
    # Old measurements are hints. Only the caller selects files and repetitions.
    durations = {}
    for line in history:
        row = json.loads(line)
        seconds = row["elapsed_s"]
        if row["exit"] == 0 and math.isfinite(seconds) and seconds >= 0:
            durations[row["fixture"]] = seconds
    return sorted(files, key=lambda path: -durations.get(path, 0))


def generate_batch(files, directory):
    # opp_test maps the basename to an identifier. Keep repetitions and
    # ambiguous names on the isolated path so they cannot overwrite each other.
    names = [Path(path).name for path in files]
    if len(set(names)) != len(names) or not all(re.fullmatch(r"[a-zA-Z0-9_]+\.test", name) for name in names):
        return False
    result = subprocess.run(["opp_test", "gen", "-w", directory, *map(os.path.abspath, files)])
    # Retry individually on errors to retain per-fixture diagnostics and --keep-going.
    return result.returncode == 0


def main():
    parser = argparse.ArgumentParser(prog="tests/run-test", description=__doc__)
    parser.add_argument("-j", "--jobs", type=int, required=True)
    parser.add_argument("--keep-going", action="store_true", help="run every fixture even after failures")
    parser.add_argument("--longest-first", type=Path, help="order selected fixtures by previous JSON lines")
    parser.add_argument("--batch-generate", action="store_true", help="extract distinct fixtures together before starting workers")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--durations", type=Path, help="record elapsed seconds without wrapping the simulator")
    output.add_argument("--profile", type=Path, help="write per-fixture JSON lines (Bash 5)")
    parser.add_argument("files", nargs="+", metavar="FILE.test")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    runner = Path(__file__).with_name("run-test")
    if args.longest_first:
        with args.longest_first.open() as history:
            args.files = longest_first(args.files, history)
    destination = args.profile or args.durations
    if not destination and not args.keep_going and not args.batch_generate and (args.jobs == 1 or len(args.files) == 1):
        os.execv(runner, [runner, *args.files])

    if destination and destination.exists():
        parser.error(f"timing output already exists: {destination}")
    pending = iter(args.files)
    failed = threading.Event()
    lock = threading.Lock()

    def worker():
        while True:
            with lock:
                if failed.is_set() and not args.keep_going:
                    return
                path = next(pending, None)
                if path is None:
                    return
            # Keep each fixture's diagnostics together, even for verbose failures.
            phases = tempfile.NamedTemporaryFile() if args.profile else nullcontext()
            with tempfile.TemporaryFile() as log, phases as timing:
                env = dict(os.environ, RODAS_TIMING=timing.name) if timing else None
                if generated:
                    env = dict(env or os.environ, RODAS_GENERATED_DIR=generated)
                start = time.monotonic()
                result = subprocess.run([runner, path], stdout=log, stderr=subprocess.STDOUT, env=env)
                elapsed = time.monotonic() - start
                if result.returncode:
                    failed.set()
                with lock:
                    if profile:
                        row = dict(fixture=path, elapsed_s=elapsed, exit=result.returncode)
                        lines = timing.readlines() if timing else []
                        if lines:
                            begin, build, end = map(float, lines[0].split())
                            row.update(generate_s=build - begin, build_s=end - build)
                        if len(lines) > 1:
                            row.update(json.loads(lines[1]))
                        print(json.dumps(row), file=profile, flush=True)
                    print(f"--- {path} (exit {result.returncode})", flush=True)
                    log.seek(0)
                    shutil.copyfileobj(log, sys.stdout.buffer)
                    sys.stdout.flush()

    workers = min(args.jobs, len(args.files))
    stream = destination.open("x") if destination else nullcontext()
    batch = tempfile.TemporaryDirectory(prefix=".rodas-test.", dir=runner.parent) if args.batch_generate else nullcontext()
    with stream as profile, batch as directory, ThreadPoolExecutor(max_workers=workers) as pool:
        generated = directory if directory and generate_batch(args.files, directory) else None
        futures = [pool.submit(worker) for _ in range(workers)]
        for future in futures:
            future.result()
    return int(failed.is_set())


if __name__ == "__main__":
    sys.exit(main())
