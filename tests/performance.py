"""Measure checked commands and compare successful CI runs on matching workloads."""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time


def measure(path, command):
    start = time.perf_counter()
    subprocess.run(command, check=True)
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    path.write_text(json.dumps(dict(elapsed_seconds=time.perf_counter() - start,
                                    cpu_seconds=usage.ru_utime + usage.ru_stime,
                                    peak_rss_kib=usage.ru_maxrss)))


def simulation(folder):
    result = {name: json.loads((folder / f"{name}.json").read_text()) for name in ("build", "smoke", "native")}
    stats = dict(line.split() for line in (folder / "ccache.txt").read_text().splitlines())
    hits = int(stats["direct_cache_hit"]) + int(stats["preprocessed_cache_hit"])
    total = hits + int(stats["cache_miss"])
    result["compiler"] = dict(hits=hits, calls=total)
    result["framework"] = (folder / "framework.txt").read_text().strip()
    result["workload"] = (folder / "workload.txt").read_text().strip()
    return result


def delta(current, previous):
    if not previous:
        return "—"
    return f"{100 * (current / previous - 1):+.1f}%"


def report(current, prior):
    print("### Performance")
    print(f"Commit `{current['commit'][:12]}`")
    if prior:
        print(f"compared with `{prior['commit'][:12]}` where inputs match.")
    print("\n| Check | Wall s | Change | CPU s | Peak MiB | Change |")
    print("|---|---:|---:|---:|---:|---:|")

    def row(label, sample, previous):
        elapsed, peak = sample["elapsed_seconds"], sample["peak_rss_kib"]
        print(f"| {label} | {elapsed:.3f} | {delta(elapsed, previous.get('elapsed_seconds'))} "
              f"| {sample['cpu_seconds']:.3f} | {peak / 1024:.1f} | {delta(peak, previous.get('peak_rss_kib'))} |")

    replay = current["replay"]
    old = prior.get("replay", {})
    if old and replay["input_sha256"] == old["input_sha256"]:
        if replay["output_sha256"] != old["output_sha256"]:
            raise ValueError("Identical replay input produced different output. Review correctness before comparing.")
    else:
        old = {}
    row("Connected replay", replay, old)
    for mode in ("debug", "release"):
        run = current[mode]
        old = prior.get(mode, {})
        if old.get("workload") != run["workload"]:
            old = {}
        for step in ("build", "smoke", "native"):
            row(f"{mode} {step}", run[step], old.get(step, {}))
    print("\n| Mode | Framework cache | Compiler hits | Previous hits |")
    print("|---|---|---:|---:|")

    def rate(stats):
        return f"{stats['hits']}/{stats['calls']} ({100 * stats['hits'] / stats['calls']:.1f}%)" if stats["calls"] else "—"

    for mode in ("debug", "release"):
        run, old = current[mode], prior.get(mode, {})
        previous = rate(old["compiler"]) if old.get("workload") == run["workload"] else "—"
        print(f"| {mode} | {run['framework']} | {rate(run['compiler'])} | {previous} |")
    print("\nPeak memory is the largest process RSS. Timings exclude framework setup and are advisory.")


def main():
    if sys.argv[1] == "measure":
        measure(Path(sys.argv[2]), sys.argv[3:])
        return
    folder, history = map(Path, sys.argv[2:])
    current = dict(commit=os.environ["GITHUB_SHA"],
                   replay=json.loads((folder / "replay-benchmark/replay.json").read_text()),
                   debug=simulation(folder / "verification-debug"),
                   release=simulation(folder / "verification-release"))
    prior = json.loads(history.read_text()) if history.exists() else {}
    report(current, prior)
    history.parent.mkdir(parents=True, exist_ok=True)
    history.write_text(json.dumps(current, indent=2) + "\n")


if __name__ == "__main__":
    main()
