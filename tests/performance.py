"""Measure checked commands and compare successful CI runs on matching workloads."""
from collections import Counter, defaultdict
import hashlib
import json
from math import ceil
import os
from pathlib import Path
import resource
from statistics import median
import subprocess
import sys
import time


def measure(path, command):
    start = time.perf_counter()
    subprocess.run(command, check=True)
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    sample = dict(elapsed_seconds=time.perf_counter() - start,
                  cpu_seconds=usage.ru_utime + usage.ru_stime, peak_rss_kib=usage.ru_maxrss)
    if path.stem in ("build", "smoke", "native"):
        entries = subprocess.check_output(["git", "ls-files", "-s", "-z"]).split(b"\0")[:-1]
        sample["inputs"] = fingerprint(path.stem, entries, command,
                                       os.getenv("OMNETPP_NED_PACKAGE_EXCLUSIONS", ""))
    path.write_text(json.dumps(sample))


def fingerprint(phase, entries, command, exclusions):
    """Compare code changes on the same simulation inputs, ignoring reports."""
    def relevant(name):
        if phase == "build":
            return name in ("Makefile", "setenv") or (
                name.startswith("src/") and name.endswith((".cc", ".cpp", ".h", ".msg")))
        if name in ("setenv", "bin/rodas", ".nedfolders"):
            return True
        # Native fixtures also include configurations from the examples and showcases.
        if name.startswith(("examples/", "showcases/", "src/")):
            return name.endswith((".ned", ".ini", ".xml", ".sumocfg"))
        if phase == "smoke":
            return name == "tests/smoke"
        return name in ("Makefile", "tests/run-test", "tests/run-extended", "tests/parallel-fixtures.py") or (
            name.startswith("tests/") and name.endswith((".test", ".cc", ".cpp", ".h", ".ned",
                                                        ".ini", ".xml", ".sumocfg", ".bin", ".uper")))

    digest = hashlib.sha256(json.dumps([phase, command, exclusions]).encode())
    for entry in entries:
        if relevant(os.fsdecode(entry.split(b"\t", 1)[1])):
            digest.update(b"\0" + entry)
    return digest.hexdigest()


def same_phase(current, previous, phase):
    return current[phase].get("inputs") == previous[phase].get("inputs")


def fixture_family(path):
    return path.removeprefix("tests/").removeprefix("protocol/").split("/")[0]


def probe_groups(lines):
    """Each worker writes one build marker after its own ccache records."""
    groups = {}
    counts = Counter()
    for line in lines:
        if not line.startswith("# build\t"):
            counts[line] += 1
            continue
        _, path, start, end = line.split("\t")
        family = fixture_family(path)
        group = groups.setdefault(family, dict(builds=0, seconds=0, hits=0, misses=0))
        group["builds"] += 1
        group["seconds"] += float(end) - float(start)
        group["hits"] += counts["direct_cache_hit"] + counts["preprocessed_cache_hit"]
        group["misses"] += counts["cache_miss"]
        counts.clear()
    return groups


def percentiles(seconds):
    ordered = sorted(seconds)
    # Nearest rank, including the maximum for fewer than ten observations.
    return dict(count=len(ordered), median=median(ordered), p90=ordered[ceil(0.9 * len(ordered)) - 1])


def fixture_groups(path):
    groups = defaultdict(list)
    with path.open() as stream:
        for line in stream:
            row = json.loads(line)
            groups[fixture_family(row["fixture"])].append(row["elapsed_s"])
    return {family: dict(seconds=sum(times), **percentiles(times)) for family, times in groups.items()}


def simulation(folder):
    result = {name: json.loads((folder / f"{name}.json").read_text()) for name in ("build", "smoke", "native")}
    setup = folder / "setup.json"
    if setup.exists():
        result["setup"] = json.loads(setup.read_text())
    stats = dict(line.split() for line in (folder / "ccache.txt").read_text().splitlines())
    hits = int(stats["direct_cache_hit"]) + int(stats["preprocessed_cache_hit"])
    total = hits + int(stats["cache_miss"])
    result["compiler"] = dict(hits=hits, calls=total)
    # ccache logs one result per line. A direct miss may still hit after preprocessing.
    log = folder / "native-compiler.log"
    if log.exists():
        lines = log.read_text().splitlines()
        result["native"]["probe_groups"] = probe_groups(lines)
        counts = Counter(lines)
        hits = counts["direct_cache_hit"] + counts["preprocessed_cache_hit"]
        result["native"]["compiler"] = dict(hits=hits, calls=hits + counts["cache_miss"])
    durations = folder / "durations.jsonl"
    if durations.exists():
        result["native"]["fixture_groups"] = fixture_groups(durations)
    result["framework"] = (folder / "framework.txt").read_text().strip()
    result["workload"] = (folder / "workload.txt").read_text().strip()
    result["cpu"] = (folder / "cpu.txt").read_text().strip()
    return result


def delta(current, previous):
    if not previous:
        return "—"
    return f"{100 * (current / previous - 1):+.1f}%"


def previous_commits(current, prior):
    """Keep the latest sample of each earlier commit, newest first."""
    if not prior:
        return []
    seen = {current["commit"]}
    history = []
    for record in [prior, *prior.get("history", [])]:
        if record["commit"] not in seen:
            seen.add(record["commit"])
            history.append({key: value for key, value in record.items() if key != "history"})
            if len(history) == 12:
                break
    return history


def sustained_changes(current, history):
    def compare(label, sample, previous):
        if len(previous) < 4:
            return
        baseline = median(item["elapsed_seconds"] for item in previous[1:])
        if baseline > 0 and min(sample["elapsed_seconds"], previous[0]["elapsed_seconds"]) >= 1.2 * baseline:
            print(f"\n**Sustained slowdown in {label}** on the last two matching commits "
                  f"({previous[0]['elapsed_seconds']:.3f} s and {sample['elapsed_seconds']:.3f} s). "
                  f"The preceding {len(previous) - 1} had a median of {baseline:.3f} s.")

    replay = current["replay"]
    compare("connected replay", replay, [item["replay"] for item in history
                                        if item["replay"]["input_sha256"] == replay["input_sha256"]
                                        and item["replay"]["output_sha256"] == replay["output_sha256"]])
    for mode in ("debug", "release"):
        run = current[mode]
        matching = [item[mode] for item in history if item[mode]["workload"] == run["workload"]]
        if "setup" in run:
            setup = run["setup"]
            compare(f"{mode} setup", setup, [item["setup"] for item in matching if "setup" in item
                                            and item["setup"]["packages"] == setup["packages"]
                                            and item["setup"]["compiler"] == setup["compiler"]])
        for step in ("build", "smoke", "native"):
            compare(f"{mode} {step}", run[step], [item[step] for item in matching if same_phase(run, item, step)])


def warm_native(sample):
    cache = sample.get("compiler", {})
    return cache.get("calls", 0) > 0 and cache["hits"] >= 0.95 * cache["calls"]


def native_trend(mode, run, history):
    """Compare two disjoint windows of warm runs on the same runner CPU model."""
    cpu = run.get("cpu")
    if not cpu:
        return

    if not warm_native(run["native"]):
        return
    samples = [run["native"]]
    for item in history:
        old = item[mode]
        if (old.get("cpu") == cpu and old["workload"] == run["workload"]
                and same_phase(run, old, "native") and warm_native(old["native"])):
            samples.append(old["native"])
    times = [sample["elapsed_seconds"] for sample in samples]
    if len(times) >= 3:
        summary = percentiles(times)
        hits = sum(sample["compiler"]["hits"] for sample in samples)
        calls = sum(sample["compiler"]["calls"] for sample in samples)
        print(f"\n{mode.capitalize()} on {cpu} across {len(times)} matching warm commits had "
              f"a native median of {summary['median']:.2f} s and P90 of {summary['p90']:.2f} s "
              f"with {hits}/{calls} compiler hits ({100 * hits / calls:.1f}%).")
    if len(times) < 6:
        print(f"\n{mode.capitalize()} native trend needs six matching warm commits on this CPU model "
              f"({len(times)} available).")
        return
    recent, earlier = median(times[:3]), median(times[3:6])
    print(f"\n{mode.capitalize()} warm native median on this CPU model changed from {earlier:.2f} s "
          f"to {recent:.2f} s ({delta(recent, earlier)}) across two groups of three matching commits.")
    if earlier > 0 and recent * 10 >= earlier * 11:
        print("\n**Review gradual native slowdown.** Repeat the current commit and compare fixture durations.")


def native_diagnostics(mode, run, old):
    sample = run["native"]
    fixtures = sample.get("fixture_groups")
    if fixtures:
        print(f"\n#### {mode.capitalize()} native fixtures")
        print("\n| Family | Fixtures | Median s | P90 s | Worker seconds |")
        print("|---|---:|---:|---:|---:|")
        for family, group in sorted(fixtures.items(), key=lambda item: -item[1]["seconds"]):
            print(f"| {family} | {group['count']} | {group['median']:.2f} | {group['p90']:.2f} | {group['seconds']:.2f} |")
        print("\nWorker seconds include probe builds and simulation. Parallel fixtures overlap.")
    groups = sample.get("probe_groups")
    if groups:
        print(f"\n#### {mode.capitalize()} probe builds")
        print("\n| Family | Builds | Hits | Misses | Worker seconds |")
        print("|---|---:|---:|---:|---:|")
        for family, group in sorted(groups.items(), key=lambda item: -item[1]["seconds"]):
            print(f"| {family} | {group['builds']} | {group['hits']} | {group['misses']} | {group['seconds']:.2f} |")
        print("\nWorker seconds sum overlapping Makefile generation, compilation and linking.")
    stats = sample.get("compiler")
    if not stats or not stats["calls"]:
        return
    misses = stats["calls"] - stats["hits"]
    print(f"\n{mode.capitalize()} native compilation had {misses} misses in {stats['calls']} cacheable calls.")
    if misses >= 10 and misses >= 0.1 * stats["calls"]:
        print("Review `native-compiler.log` for repeated misses before interpreting elapsed time.")
    if old.get("workload") != run["workload"] or not same_phase(run, old, "native"):
        return
    previous = old["native"]
    if not warm_native(sample) or not warm_native(previous):
        return
    baseline = previous["elapsed_seconds"]
    if baseline > 0 and sample["elapsed_seconds"] >= max(baseline * 1.2, baseline + 5):
        print(f"\n**Warm native slowdown in {mode}** against the previous matching run. "
              "Repeat this commit to check for runner variation.")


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
            previous = old[step] if old and same_phase(run, old, step) else {}
            row(f"{mode} {step}", run[step], previous)
    print("\n| Mode | Framework cache | Compiler hits | Previous hits |")
    print("|---|---|---:|---:|")

    def rate(stats):
        return f"{stats['hits']}/{stats['calls']} ({100 * stats['hits'] / stats['calls']:.1f}%)" if stats["calls"] else "—"

    for mode in ("debug", "release"):
        run, old = current[mode], prior.get(mode, {})
        comparable = old.get("workload") == run["workload"] and all(
            same_phase(run, old, step) for step in ("build", "native"))
        previous = rate(old["compiler"]) if comparable else "—"
        print(f"| {mode} | {run['framework']} | {rate(run['compiler'])} | {previous} |")
    print("\nPeak memory is the largest process RSS. Timings are advisory.")
    if any("setup" in current[mode] for mode in ("debug", "release")):
        print("\n| Mode | Setup s | Ubuntu packages | RODAS compiler cache |")
        print("|---|---:|---|---|")
        for mode in ("debug", "release"):
            setup = current[mode].get("setup")
            if setup:
                print(f"| {mode} | {setup['elapsed_seconds']} | {setup['packages']} | {setup['compiler']} |")
        print("\nSetup covers package installation, concurrent "
              "source checkouts and compiler cache restore. A package fallback means the mirror was needed "
              "after a cache hit.")

    history = previous_commits(current, prior)
    for mode in ("debug", "release"):
        native_diagnostics(mode, current[mode], prior.get(mode, {}))
        native_trend(mode, current[mode], history)
        cpu = current[mode].get("cpu")
        previous_cpu = prior.get(mode, {}).get("cpu")
        if cpu:
            change = f" (previously {previous_cpu})" if previous_cpu and previous_cpu != cpu else ""
            print(f"\n{mode.capitalize()} runner CPU {cpu}{change}.")

    sustained_changes(current, history)
    return history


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
    current["history"] = report(current, prior)
    history.parent.mkdir(parents=True, exist_ok=True)
    history.write_text(json.dumps(current, indent=2) + "\n")


if __name__ == "__main__":
    main()
