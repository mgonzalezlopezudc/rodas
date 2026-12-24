"""Schedule independent invocations of tests/run-test with bounded concurrency."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time


def main():
    parser = argparse.ArgumentParser(prog="tests/run-test", description=__doc__)
    parser.add_argument("-j", "--jobs", type=int, required=True)
    parser.add_argument("--keep-going", action="store_true", help="run every fixture even after failures")
    parser.add_argument("--profile", type=Path, help="write per-fixture JSON lines (Bash 5)")
    parser.add_argument("files", nargs="+", metavar="FILE.test")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    runner = Path(__file__).with_name("run-test")
    if not args.profile and not args.keep_going and (args.jobs == 1 or len(args.files) == 1):
        os.execv(runner, [runner, *args.files])

    if args.profile and args.profile.exists():
        parser.error(f"profile already exists: {args.profile}")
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
            with tempfile.TemporaryFile() as log, (tempfile.NamedTemporaryFile() if profile else nullcontext()) as timing:
                env = dict(os.environ, RODAS_TIMING=timing.name) if profile else None
                start = time.monotonic()
                result = subprocess.run([runner, path], stdout=log, stderr=subprocess.STDOUT, env=env)
                elapsed = time.monotonic() - start
                if result.returncode:
                    failed.set()
                with lock:
                    if profile:
                        row = dict(fixture=path, elapsed_s=elapsed, exit=result.returncode)
                        lines = timing.readlines()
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
    with (args.profile.open("x") if args.profile else nullcontext()) as profile, ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(worker) for _ in range(workers)]
        for future in futures:
            future.result()
    return int(failed.is_set())


if __name__ == "__main__":
    sys.exit(main())
