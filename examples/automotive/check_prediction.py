# SPDX-License-Identifier: LGPL-3.0-or-later
"""Read a completed prediction study. Keep the adverse trajectories in the table."""
import argparse
from collections import defaultdict
from decimal import Decimal
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

from prediction import study
import check as resilience  # study adds the resilience helpers to the search path

PS, require = resilience.PS, resilience.require


def read(folder, run):
    case, policy, seed = run
    log = (folder / "run.log").read_text()
    urban = case in study.URBAN
    network = "UrbanNetwork" if urban else "BrakeFaultNetwork" if case in study.FAULTS else "UrbanJunction"
    duration = 30 if urban else 16
    require(f"Simulation time limit reached -- at t={duration}s," in log and "<!> Error" not in log, run)
    path, = folder.glob("*.vec")
    with path.open() as stream:
        header = [next(stream).strip() for _ in range(24)]
    identity, = [line[4:] for line in header if line.startswith("run ")]
    require("Assigned runID=" + identity + "\n" in log and f"attr configname {case}" in header and
            f"attr seedset {seed}" in header and f"attr runnumber {seed}" in header and
            any(s.startswith("attr network ") and s.endswith("." + network) for s in header) and
            'config *.car.perception.policyMode ' + json.dumps(json.dumps(policy)) in header, run)
    v = resilience.junction.acf.events(path)
    starts = [t / PS for t, _ in v["sink.brakeApplied"]]
    row = dict(name=folder.name, risk_s=next((t / PS for t, level in v["car.perception.risk"] if level), None),
               onset_s=starts[0] if starts else None, interventions=len(starts),
               submitted=len(v["roadside.perception.submitted"]))
    if urban:
        sources = {int(line.split("|")[2].split()[1]) for line in log.splitlines()
                   if "|UrbanNetwork.car.perception|Accepted " in line}
        require({100, 101, 103} <= sources and ("SUMO sample eastbound." in log) == (case == "UrbanBusy"), run)
        return row, []
    if case in study.FAULTS:
        samples, inputs, reports, _ = resilience.observations(log, case)
        gap, impact, jerk = resilience.motion(samples, case)
        row.update(clearance_m=round(gap, 6), contact=gap <= 0, impact_mps=impact,
                   jerk_mps3=round(jerk, 4), reports=len(reports))
        if case == "BrakeCounterRepeat":
            t, code = v["sink.profileResult"][1]
            require(code == 2 and (t, 0) in v["sink.authenticationResult"] and
                    not any(time == t for time, _ in v["sink.brakeSerial"]), run)
        if case == "BrakeClockAhead":
            require(v["sink.authenticationResult"] and not starts, run)
        return row, inputs
    metrics, _, inputs = resilience.inspect(folder.parent, run)
    gap = metrics["clearance_m"]
    row.update({k: metrics[k] for k in ("clearance_m", "contact", "impact_mps", "jerk_mps3", "reports",
                                       "braking_s", "median_age_ms", "max_delivery_ms", "peak_busy")})
    if case == "Diverging":
        require((policy == "kalman" and gap < 0 and not starts) or
                (policy == "swept" and gap > 0 and len(starts) == 1), run)
    if case == "ClearAngle":
        require(not starts and gap > 0, run)
    conflicts, priority = [], []
    for line in log.splitlines():
        if "|UrbanJunction.car.perception|Envelope " in line:
            time, _, message = line.split("|")
            x, y, a, b, c, d, stop, margin, hit = map(float, message.split()[1:])
            if hit:
                require(hit == 1 and 0 <= a <= b <= 2 and 0 <= c <= d <= 2 and max(a, c) <= min(b, d), line)
                conflicts.append((int(Decimal(time) * PS) / PS, stop, margin))
        if "|UrbanJunction.roadside.perception|Priority " in line:
            time, _, message = line.split("|")
            _, scheme, _, margin = message.split()
            require(scheme == case.lower(), line)
            priority.append((float(time), float(margin)))
    if policy == "swept":
        if row["risk_s"] is not None:
            require(conflicts and conflicts[0][0] == row["risk_s"], run)
        row["margin_m"] = conflicts[0][2] if conflicts else None
        if case == "Repeat":
            require(len(starts) == 2 and starts[0] < 4 and 7 < starts[1] < 8 and
                    len(conflicts) == 2 and 7 < conflicts[1][0] < starts[1] and gap > 4 and
                    abs(conflicts[0][1] - (2 + 100 / 9)) < 0.0001, run)
        if case in ("Slick", "DelayedRamp"):
            delay, limit = (0.2, 0.2 * 9.80665) if case == "Slick" else (0.45, 4.5)
            ramp = limit / 10
            expected = 10 * (delay + ramp) - 10 * ramp**3 / 6 + (10 - 5 * ramp**2)**2 / (2 * limit)
            require(conflicts and abs(conflicts[0][1] - expected) < 0.0001 and
                    abs(v["sink.estimatedStoppingDistance"][0][1] - expected) < 1e-6, run)
        if case == "NearMiss" and seed == 12:
            require(0 < gap < 0.1 and not starts, run)
    if priority:
        row["priority_s"], row["priority_margin_m"] = priority[0]
    return row, inputs


def compare(rows):
    by_name = {r["name"]: r for r in rows}
    def onset(case):
        return by_name[case + "-kalman-0"]["onset_s"]
    require(by_name["Repeat-kalman-0"]["contact"] and
            by_name["Repeat-kalman-0"]["interventions"] == 1 and
            by_name["Repeat-legacy-0"]["interventions"] == 2 and
            not by_name["Repeat-legacy-0"]["contact"], "Repeat controls")
    risk = by_name["Risk-swept-0"]
    deadline = by_name["Deadline-swept-0"]
    require(2 <= risk["priority_s"] < 2.1 and risk["priority_margin_m"] > 4 and
            "priority_s" not in deadline and deadline["submitted"] == by_name["Motion-swept-0"]["submitted"] and
            by_name["Refresh-swept-0"]["submitted"] > risk["submitted"] >
            by_name["TrafficAware-swept-0"]["submitted"] > deadline["submitted"] > 0, "report scheduling")
    baseline = onset("BrakeFaultBaseline")
    require(3.44 < baseline < 3.441 and baseline < onset("BrakeCanContention") < baseline + 0.001 and
            0.049 < onset("BrakeBatching") - baseline < 0.051 and
            0.03 < onset("BrakeEthernetOverload") - baseline < 0.05 and
            3.84 < onset("BrakeCounterRepeat") < 3.841 and
            4 < onset("BrakeGatewayRestart") < 4.1 and
            3.44 < onset("BrakeRedundantFailure") < 3.45 and
            4.6 < onset("BrakeSingleFailure") < 4.7, "actuator onset")


def check(root):
    manifest = json.loads((root / "manifest.json").read_text())
    runs = list(study.matrix("Complex-swept-0" in manifest["runs"]))
    require(manifest["runs"] == list(map(study.campaign.name, runs)), "run list")
    rows, paired = [], defaultdict(list)
    for run in runs:
        case, policy, seed = run
        row, inputs = read(root / study.campaign.name(run), run)
        rows.append(row)
        if case in ("Repeat", "NoisyGap", "NearMiss", "Buffered", "Oblique", "Diverging", "ClearAngle"):
            require(any(s.startswith("Encoded ") for _, _, s in inputs), run)
            paired["NearMiss" if case == "Buffered" else case, seed].append(inputs)
    for pair, traces in paired.items():
        require(len(traces) >= 2 and all(t == traces[0] for t in traces), pair)
    compare(rows)
    with (root / "comparison.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (root / "analysis.sha256").write_text(sha256(Path(__file__).read_bytes()).hexdigest() + "  examples/automotive/check_prediction.py\n")
    print(f"{len(rows)} runs checked in {root}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    check(parser.parse_args().root)
