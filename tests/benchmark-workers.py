"""Measure native fixture concurrency on one Linux runner with built extended libraries."""
import json
import os
from pathlib import Path
import resource
import re
import subprocess
import sys
import time

output = Path(sys.argv[1]).resolve()
output.mkdir(parents=True)
files = subprocess.check_output(["git", "ls-files", "-z", "tests/*.test"]).decode().split("\0")[:-1]
if not files:
    raise ValueError("No fixtures selected")
reference = None


def measure(label, jobs, exclude=False, profile=False):
    global reference
    command = ["tests/run-test", "--jobs", str(jobs), "--keep-going"]
    if profile:
        command.extend(["--profile", str(output / f"{label}.jsonl")])
    env = os.environ.copy()
    if exclude:
        env["OMNETPP_NED_PACKAGE_EXCLUSIONS"] = "inet.examples;inet.showcases;inet.tutorials"
    log = output / f"{label}.log"
    subprocess.run(["ccache", "--zero-stats"], check=True)
    peak = 0
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.monotonic()
    with log.open("w") as stream:
        process = subprocess.Popen(command + files, stdout=stream, stderr=subprocess.STDOUT,
                                   env=env, start_new_session=True)
        while True:
            # One session per trial. Summed RSS counts shared libraries per process.
            rows = subprocess.check_output(["ps", "-eo", "sid=,rss="], text=True)
            peak = max(peak, sum(int(rss) for sid, rss in map(str.split, rows.splitlines()) if int(sid) == process.pid))
            try:
                process.wait(timeout=0.25)
                break
            except subprocess.TimeoutExpired:
                continue
    elapsed = time.monotonic() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
    text = log.read_text()
    actual = sorted(re.findall(r"^--- (.*) \(exit 0\)$", text, re.M))
    if process.returncode or actual != files or text.count("SKIPPED: 0") != len(files):
        raise ValueError(f"Failed, missing or skipped fixture in {log}")
    counts = sorted((part.splitlines()[0], re.findall(r"^Verified (\d+) run", part, re.M))
                    for part in re.split("^--- ", text, flags=re.M)[1:])
    if reference is None:
        reference = counts
    elif reference != counts:
        raise ValueError(f"Different run counts in {log}")
    stats = dict(line.split() for line in subprocess.check_output(["ccache", "--print-stats"], text=True).splitlines())
    result = dict(label=label, jobs=jobs, elapsed_s=elapsed, cpu_s=cpu, peak_sum_rss_kib=peak,
                  cache_misses=int(stats["cache_miss"]), fixtures=len(files))
    print(json.dumps(result), flush=True)
    with (output / "trials.jsonl").open("a") as out:
        print(json.dumps(result), file=out)


print(os.environ["MODE"], os.cpu_count(), flush=True)
measure("warmup", 2)
measure("normal", 2, profile=True)
measure("exclude", 2, exclude=True, profile=True)
for repeat, order in enumerate(((2, 4, 8), (4, 8, 2), (8, 2, 4)), 1):
    for jobs in order:
        measure(f"round{repeat}-{jobs}", jobs)
    measure(f"limited{repeat}", 2, exclude=True)
