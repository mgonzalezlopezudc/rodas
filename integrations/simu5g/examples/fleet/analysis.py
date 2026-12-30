# SPDX-License-Identifier: LGPL-3.0-or-later
"""Summarize complete, paired fleet campaigns. Requires SciPy."""

import argparse
from collections import defaultdict
import csv
from itertools import product
import json
import math
from pathlib import Path
from statistics import mean, stdev
import xml.etree.ElementTree as ET

from scipy.stats import t as student

from campaign import PATHS, digest
import snapshot
from traffic import LOAD


def rows(path):
    with path.open() as stream:
        yield from csv.DictReader(stream)


def check(valid, context):
    if not valid:
        raise ValueError(f"Inconsistent campaign evidence at {context}")


def deliveries(folder, offers, horizon):
    seen, terminal, used = set(), set(), set()
    arrivals = {}
    pc5 = folder.name == "PC5"
    for row in rows(folder / "events.csv"):
        key, time = int(row["seq"]), float(row["time_ms"])
        offer = offers[key]
        start = int(offer["time_ms"])
        check(start <= time <= horizon, (folder, row))
        if pc5:
            status = row["status"]
            if status != "dropped":
                slot, lo, width = (int(row[k]) for k in ("slot", "subchannel", "width"))
                check(0 <= lo < lo + width <= 5 and (slot + 1) / 2 == time, row)
                used.update((slot, c) for c in range(lo, lo + width))
            if status in ("retry", "duplicate"):
                check((key in arrivals) == (status == "duplicate"), row)
                continue
            check(status in ("delivered", "lost", "dropped") and key not in terminal, row)
            terminal.add(key)
            if status != "delivered":
                continue
        else:
            event = row["event"]
            if event == "offer":
                check(key not in seen and start == time and row["node"] == offer["src"], row)
                seen.add(key)
                continue
            check(key in seen and row["node"] == offer["dst"], row)
            if event in ("ingress", "forward"):
                continue
            check(event == "delivered" and key not in arrivals, row)
        arrivals[key] = time
    check((terminal if pc5 else seen) == set(offers), folder)
    # Count the union of occupied cells, including collisions, through the last delay budget.
    return arrivals, 100 * len(used) / ((horizon - 800 + 20) * 2 * 5) if pc5 else None


def average(values):
    return mean(values) if values else None


def measures(offers, arrivals, horizon, speeds):
    sources = defaultdict(list)
    delays, distances = [], []
    for key, row in offers.items():
        src, start = int(row["src"]), int(row["time_ms"])
        end = arrivals.get(key)
        sources[src].append((start, end))
        if end is None:
            continue
        delays.append(end - start)
        if row["kind"] == "DENM":
            speed = speeds[start // 100 * 100, int(row["dst"])]
            distances.append(speed * (end - start) / 1000 + speed**2 / 9)
    first, age, worst = [], [], 0
    for packets in sources.values():
        loss = 0
        for _, end in packets:
            loss = loss + 1 if end is None else 0
            worst = max(worst, loss)
        updates = sorted((end, start) for start, end in packets if end is not None)
        if not updates:
            continue
        initial, version = updates[0]
        first.append(initial - packets[0][0])
        last, area = initial, 0
        for now, stamp in updates[1:] + [(horizon, horizon)]:
            if stamp > version:
                area += (now - last) * ((last + now) / 2 - version)
                last, version = now, stamp
        if initial < horizon:
            age.append(area / (horizon - initial))
    n = len(offers)
    return dict(offers=n, delivered=len(delays), pdr=100*len(delays)/n,
                timely=100*sum(d <= 50 for d in delays)/n, delay_ms=average(delays),
                p95_ms=sorted(delays)[math.ceil(.95*len(delays))-1] if delays else None,
                worst_burst=worst, informed_pct=100*len(first)/len(sources), first_ms=average(first),
                age_ms=average(age), projected_m=average(distances))


def trial(folder, case, periods, plan):
    meta = json.loads((folder / "trial.json").read_text())
    road, cars, seed = case
    check((meta["scenario"], meta["cars"], meta["seed"], meta["periods"]) == (*case, periods), folder)
    check(set(meta["runs"]) == set(PATHS), folder)
    check(meta.get("plan") == plan, folder)
    for name in ("traffic.csv", "mobility.csv", "motion.txt", "collisions.xml"):
        check(meta["inputs"][name] == digest(folder / name), folder / name)
    collisions = len(ET.parse(folder / "collisions.xml").findall("collision"))
    offers = {int(r["seq"]): r for r in rows(folder / "traffic.csv")}
    check(set(offers) == set(range(1, cars*periods+1)), folder)
    speeds = {(int(r["time_ms"]), int(r["id"])): float(r["speed_mps"]) for r in rows(folder / "mobility.csv")}
    horizon = 800 + periods * 100
    paths = {}
    for path, run in meta["runs"].items():
        target = folder / path
        if plan:
            check(snapshot.reusable(target, run), target)
        else:
            check(digest(target / "events.csv") == run["sha256"] and run["id"].startswith(path + "-0-")
                  and f"Assigned runID={run['id']}\n" in (target / "run.log").read_text(), target)
        paths[path] = deliveries(target, offers, horizon)
    g5, uu = paths["G5"][0], paths["Uu"][0]
    paths["Hybrid"] = {k: min(p[k] for p in (g5, uu) if k in p) for k in g5.keys() | uu.keys()}, None
    for kind in ["All"] + [name for name, _ in LOAD]:
        selected = {k: o for k, o in offers.items() if kind == "All" or o["kind"] == kind}
        results = {}
        for path, (arrivals, busy) in paths.items():
            results[path] = dict(**measures(selected, arrivals, horizon, speeds),
                                 occupied_pct=busy if kind == "All" else None)
        for a, b in (("Hybrid", "G5"), ("MEC", "Uu")):
            results[a + "-" + b] = {k: v - results[b][k] if v is not None and results[b][k] is not None else None
                                    for k, v in results[a].items()}
        for path, values in results.items():
            yield dict(road=road, cars=cars, kind=kind, path=path, seed=seed, collisions=collisions, **values)


def save(path, records):
    with path.open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaigns", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    records, provenance, groups = [], [], defaultdict(list)
    cases = set()
    manifests = [json.loads((root / "manifest.json").read_text()) for root in args.campaigns]
    for root, manifest in zip(args.campaigns, manifests):
        for key in ("libraries", "sumo"):
            check(manifest[key] == manifests[0][key], root)
        check(manifest.get("runtime") == manifests[0].get("runtime"), root)
        plan = snapshot.plan_id(manifest) if "runtime" in manifest else None
        check(manifest.get("plan") == plan, root)
        design = manifest["args"]
        expected = set(product(design["roads"], design["sizes"], design["seeds"]))
        check(expected == {tuple(case) for case in manifest["cases"]}, root)
        periods = design["periods"]
        check(periods == manifests[0]["args"]["periods"], root)
        for case in manifest["cases"]:
            check(tuple(case) not in cases, case)
            cases.add(tuple(case))
            folder = root / "{}-{}-{}".format(*case)
            records.extend(trial(folder, case, periods, plan))
            provenance.append(json.loads((folder / "trial.json").read_text()))
    for r in records:
        groups[r["road"], r["cars"], r["kind"], r["path"]].append(r)
    summary = []
    for keys, samples in sorted(groups.items()):
        n = len(samples)
        row = dict(zip(("road", "cars", "kind", "path"), keys), seeds=n)
        scale = student.ppf(.975, n-1)/math.sqrt(n) if n >= 3 else None
        for metric in samples[0]:
            if metric in row or metric in ("seed", "collisions"):
                continue
            values = [s[metric] for s in samples if s[metric] is not None]
            complete = len(values) == n
            row[metric] = round(mean(values), 6) if complete else None
            half = scale*stdev(values) if complete and scale is not None else None
            row[metric + "_ci"] = round(half, 6) if half is not None else None
        summary.append(row)
    args.output.mkdir(parents=True, exist_ok=True)
    save(args.output / "trials.csv", records)
    save(args.output / "summary.csv", summary)
    for manifest in manifests:
        manifest["libraries"] = {Path(k).name: v for k, v in manifest["libraries"].items()}
    (args.output / "inputs.json").write_text(json.dumps(dict(manifests=manifests, trials=provenance), indent=2))
    (args.output / "summary.js").write_text("window.results = " + json.dumps(summary, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    main()
