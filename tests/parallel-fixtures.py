"""Schedule independent invocations of tests/run-test with bounded concurrency."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading


def main():
    parser = argparse.ArgumentParser(prog="tests/run-test", description=__doc__)
    parser.add_argument("-j", "--jobs", type=int, required=True)
    parser.add_argument("--keep-going", action="store_true", help="run every fixture even after failures")
    parser.add_argument("files", nargs="+", metavar="FILE.test")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    runner = Path(__file__).with_name("run-test")
    if not args.keep_going and (args.jobs == 1 or len(args.files) == 1):
        os.execv(runner, [runner, *args.files])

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
            with tempfile.TemporaryFile() as log:
                result = subprocess.run([runner, path], stdout=log, stderr=subprocess.STDOUT)
                if result.returncode:
                    failed.set()
                with lock:
                    print(f"--- {path} (exit {result.returncode})", flush=True)
                    log.seek(0)
                    shutil.copyfileobj(log, sys.stdout.buffer)
                    sys.stdout.flush()

    workers = min(args.jobs, len(args.files))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(worker) for _ in range(workers)]
        for future in futures:
            future.result()
    return int(failed.is_set())


if __name__ == "__main__":
    sys.exit(main())
