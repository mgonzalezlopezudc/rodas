# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check the resilience experiments and publish paired results and replay data."""
import argparse
import base64
from collections import defaultdict
import csv
from decimal import Decimal
import gzip
import importlib.util
import json
import math
from pathlib import Path
import random
from statistics import mean, median
import struct
import subprocess
import tempfile

import campaign

spec = importlib.util.spec_from_file_location("junction", campaign.HERE.parent / "intersection/check.py")
junction = importlib.util.module_from_spec(spec)
spec.loader.exec_module(junction)
require, PS, MS = junction.require, junction.PS, junction.MS


def observations(log, case):
    positions, signals, inputs, reports, visibility = {}, {}, [], [], []
    for line in log.splitlines():
        if line.count("|") != 2 or not line[0].isdigit():
            continue
        time, module, message = line.split("|")
        t = int(Decimal(time) * PS)
        f = message.split()
        if message.startswith(("SUMO sample ", "SUMO person sample ")):
            name, start = (f[3], 5) if f[1] == "person" else (f[2], 3)
            frame = positions.setdefault(t, {})
            require(name not in frame, line)
            frame[name] = list(map(float, f[start:start + 4]))
        elif message.startswith("SUMO signal centre "):
            require(t not in signals, line)
            signals[t] = f[3]
        elif module.endswith(".car.perception"):
            if message.startswith("Accepted ") and f[1] != "102":
                reports.append((t, int(f[1]), int(Decimal(f[3]) * PS)))
            elif message.startswith("Sensor walker "):
                visibility.append([t / PS, int(f[2])])
        elif module.endswith((".roadside.perception", ".observer.perception")) and message.startswith(
                ("Sensor ", "Detection ", "Encoded ")):
            inputs.append((time, module, message))
    grid = list(range(20 * MS, 16 * PS + 1, 20 * MS))
    require(list(positions) == list(signals) == grid, case)
    samples = [[t / PS, frame, signals[t]] for t, frame in positions.items() if "car" in frame]
    require([s[0] for s in samples] == [t / PS for t in grid[:len(samples)]], case)
    require(len(samples) == 800 or (case == "Fast" and samples[-1][1]["car"][0] > 199), case)
    require(all(0 <= t - measured <= 500 * MS for t, _, measured in reports), case)
    return samples, inputs, reports, visibility


def motion(samples, case):
    # The car's SUMO reference is its front bumper. Measure only pedestrians.
    gap, impact, speeds = math.inf, None, []
    walkers = ["walker", "walker2"] if case in ("Complex", "Slow", "Fast", "Repeat") else ["walker"]
    for _, frame, _ in samples:
        x, y, angle, speed = frame["car"]
        require(angle == 90 and y == 58.4 and 0 <= speed <= 20, (case, frame["car"]))
        speeds.append(speed)
        for name in walkers:
            px, py = frame[name][:2]
            distance = math.hypot(max(x - 4.5 - px, px - x, 0), max(abs(py - y) - 0.9, 0)) - 0.3
            if distance <= 0 and impact is None:
                impact = speed
            gap = min(gap, distance)
    # Includes SUMO acceleration changes when stopping or pulling away.
    jerk = max(abs(a - 2 * b + c) for a, b, c in zip(speeds, speeds[1:], speeds[2:])) / 0.02**2
    return gap, impact, jerk


def packet_events(folder):
    events = []
    for file, label, link in (("can", "Source CAN FD", 227), ("sent", "Talker", 1),
                              ("received", "Listener", 1), ("target", "Destination CAN FD", 227)):
        path = folder / (file + ".pcap")
        buf, offset = path.read_bytes(), 24
        for frame in junction.acf.capture(path, link):
            sec, usec = struct.unpack_from("<II", buf, offset)
            offset += 16 + len(frame)
            if link == 1 and frame[12:14] != b"\x22\xf0":
                continue
            events.append([sec + usec / 1e6, "ethernet" if link == 1 else "can", label, frame.hex()])
    return events


def estimates(v):
    states = v["car.perception.policyState"]
    points = defaultdict(list)
    for x, y, sigma in zip(*(v["car.perception.predicted" + key] for key in ("X", "Y", "Sigma")), strict=True):
        require(x[0] == y[0] == sigma[0] and sigma[1] >= 0, (x, y, sigma))
        points[x[0]].append((x[1], y[1], sigma[1]))
    result = []
    for t, state in states:
        require(state in (0, 1, 2) and (not state or points[t]), t)
        for point in (points[t] if state else [(None, None, None)]):
            result.append([t / PS, int(state), *point])
    return result


def inspect(root, run):
    case, policy, seed = run
    folder = root / campaign.name(run)
    log, v = junction.read_run(folder, case, seed)
    with next(folder.glob("*.vec")).open() as stream:
        header = [next(stream).strip() for _ in range(20)]
    require("attr network rodas.examples.automotive.intersection.UrbanJunction" in header and
            'config *.car.perception.policyMode ' + json.dumps(json.dumps(policy)) in header, run)
    samples, inputs, reports, visibility = observations(log, case)
    gap, impact, jerk = motion(samples, case)
    count, _, delays = junction.check_commands(folder, folder.name, v)
    starts = [t for t, _ in v["sink.brakeApplied"]]
    ends = [t for t, _ in v["sink.brakeReleased"]]
    require(len(ends) <= len(starts) <= len(ends) + 1 and
            all(b <= a for b, a in zip(ends, starts[1:])), run)
    durations = [b - a for a, b in zip(starts, ends + [16 * PS])]
    require(all(t > 0 for t in durations), run)
    trace = estimates(v)
    require(bool(trace) == (policy != "legacy"), run)
    withdrawals = [t for t, level in v["car.perception.risk"] if not level]
    if case in ("Gap", "Prediction"):
        require(v["car.perception.risk"][0] == (3040 * MS, 1), run)
        if policy == "legacy":
            require(withdrawals[0] == 3120 * MS and gap <= 0, run)
        else:
            require((3120 * MS, 2) in v["car.perception.policyState"] and
                    starts == [v["sink.brakeSerial"][0][0] + 200 * MS] and gap > 3, run)
            if case == "Prediction":
                require(withdrawals == [(6280 if policy == "predictive" else 7120) * MS], run)
                if policy == "kalman":
                    # One second without updates, with the documented initial variances.
                    sigma = dict(v["car.perception.predictedSigma"])
                    require(abs(sigma[4040 * MS] ** 2 - (0.25 + 1 + 0.25 / 3)) < 1e-8, run)
    if case == "ReferenceNear":
        require(not count and 0 < gap < 0.1, (run, gap))
    if case in ("Dry", "Ice", "LateReaction", "Saturated"):
        delay = 450 if case == "LateReaction" else 200
        require(starts == [v["sink.brakeSerial"][0][0] + delay * MS], run)
        limit = {"Ice": 0.2 * 9.80665, "Saturated": 2}.get(case, 4.5)
        ramp = limit / 10
        expected = 10 * delay / 1000 + 10 * ramp - 10 * ramp**3 / 6 + (10 - 5 * ramp**2)**2 / (2 * limit)
        (t, value), = v["sink.estimatedStoppingDistance"]
        require(t == starts[0] and abs(value - expected) < 1e-6, (run, value, expected))
        require({level for _, level in v["sink.brakeSaturated"]} == {int(limit < 4.5)}, run)
        ramp_sample = 3.52 if delay == 450 else 3.28
        speeds = {t: actors["car"][3] for t, actors, _ in samples}
        require(abs(speeds[ramp_sample] - (9.9995 if delay == 450 else 9.998)) < 1e-5 and
                abs((speeds[4.4] - speeds[4.38]) / 0.02 + limit) < 0.001, run)
    if case in ("Queued", "Fresh", "Overload"):
        require(v["car.perception.verificationDropped"] and v["car.perception.verified"], run)
        stations = [station for _, station, _ in reports]
        expected = {"Queued": [100] * 30, "Fresh": [100, 101] * 15, "Overload": []}
        require(stations == expected[case], run)
    if case == "Complex":
        actors = samples[249][1]
        require(actors["walker"][:2] == [55, 58.4] and actors["walker2"][:2] == [56.5, 58.4] and
                samples[-1][1]["turner"][2] == 180, run)
    if case == "AdaptiveBurst":
        require({n for _, n in v["roadside.perception.adaptiveInterval"]} == {100, 300}, run)
    if case == "Loss":
        require(v["car.perception.receptionLost"], run)
    ages = [(t - measured) / MS for t, _, measured in reports]
    states = v["car.perception.policyState"]
    recovery = next((t for t, state in states if state == 2), None)
    recovered = next((t for t, state in states if recovery is not None and t > recovery and state == 1), None)
    busy = v["car.wlan.localBusyRatio.localChannelBusyRatio"]
    row = dict(name=folder.name, group=case, policy=policy, seed=seed, contact=gap <= 0,
               clearance_m=round(gap, 6), impact_mps=impact, braking_s=round(sum(durations) / PS, 6),
               jerk_mps3=round(jerk, 4), median_age_ms=round(median(ages), 6) if ages else None,
               max_delivery_ms=round(max(delays) / MS, 8) if delays else None,
               peak_busy=round(max(x for _, x in busy), 6), commands=count, reports=len(reports),
               first_risk_s=next((t / PS for t, level in v["car.perception.risk"] if level), None),
               first_brake_s=starts[0] / PS if starts else None,
               interventions=len(starts), recovery_s=(recovered - recovery) / PS if recovered else None,
               drops=len(v["car.perception.verificationDropped"]), losses=len(v["car.perception.receptionLost"]))
    replay = junction.timeline(case, samples, gap, reports, v)
    replay.update(name=folder.name, group=case, policy=policy, seed=seed, metrics=row, estimates=trace, visibility=visibility)
    descriptions = {
        "Gap": "The roadside position fix disappears from 2.7 to 5 s while the van blocks local sensing.",
        "Prediction": "No new observations after 2.6 s. Compare the projected clearance with the fixed timeout.",
        "Dry": "A finite jerk ramp delays full deceleration on the high-friction road.",
        "Ice": "Low friction limits the deceleration to 1.96 m/s².",
        "Fresh": "The newest arrival replaces a waiting report while the running verification continues.",
        "Overload": "A 500 ms signature check leaves no time for delivery within the observation age limit.",
        "NoisyGap": "Sensor errors, packet loss and a two-second outage coincide on a conflict course.",
        "NearMiss": "The unbraked pedestrian clearance is about 4.8 cm. Look for unnecessary interventions.",
        "Complex": "Two walkers reach the lane together as a delivery vehicle moves beside the car.",
        "Mode2": "A periodic sender uses an experimental sidelink resource pool.",
        "Periodic": "The same periodic reports travel over ITS-G5.",
        "AdaptiveBurst": "The roadside station adapts its reporting cadence under a burst of competing messages.",
    }
    replay["description"] = descriptions.get(case, replay["description"])
    events = replay["events"]
    events.extend(packet_events(folder))
    for event in events:
        if event[1] == "send":
            event[1] = "nrv2x" if case == "Mode2" else "itsg5"
            event[2] = f"CPM submission · station {event[2]}"
    events.sort(key=lambda e: e[0])
    return row, replay, inputs


def ordered_means(rng, delta, draws=2000):
    # The per-metric differences here are homogeneous ints or finite floats.
    # Convert once to a common power-of-two denominator, matching statistics.mean.
    n = len(delta)
    ratios = [x.as_integer_ratio() for x in delta]
    scale = max(den for num, den in ratios)
    units = [num * (scale // den) for num, den in ratios]
    # Keep RNG consumption even when every resample gives the same mean.
    samples = rng.choices(units, k=draws * n)
    if min(units) == max(units):
        return [mean(delta)] * draws
    totals = sorted(sum(samples[i:i + n]) for i in range(0, len(samples), n))
    if isinstance(delta[0], int):
        return [x // n if x % n == 0 else x / n for x in totals]
    return [x / (scale * n) for x in totals]


def paired(rows, seeds):
    rng = random.Random(7100)
    by_run = {(row["group"], row["policy"], row["seed"]): row for row in rows}
    for case in campaign.TRIALS:
        for policy in campaign.POLICIES[1:]:
            for metric in ("contact", "clearance_m", "braking_s", "interventions"):
                delta = [by_run[case, policy, seed][metric] - by_run[case, "legacy", seed][metric]
                         for seed in range(seeds)]
                draws = ordered_means(rng, delta)
                yield dict(group=case, policy=policy, metric=metric, pairs=seeds,
                           difference=round(mean(delta), 6), low=round(draws[49], 6), high=round(draws[1949], 6))


def table(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(root, seeds):
    rows, cases, controls = [], [], {}
    for run in campaign.matrix(seeds):
        case, policy, seed = run
        row, replay, inputs = inspect(root, run)
        if case in campaign.TRIALS or case in ("Gap", "Prediction", "Periodic", "Mode2"):
            key = ("radio" if case in ("Periodic", "Mode2") else case, seed)
            require(any("Encoded " in s for _, _, s in inputs) and controls.setdefault(key, inputs) == inputs, run)
        rows.append(row)
        cases.append(replay)
    table(root / "comparison.csv", rows)
    if seeds:
        table(root / "paired.csv", list(paired(rows, seeds)))
    payload = json.dumps(dict(rows=rows, cases=cases), separators=(",", ":"), allow_nan=False).encode()
    encoded = base64.b64encode(gzip.compress(payload, compresslevel=5, mtime=0)).decode()
    (root / "data.js").write_text('window.RESILIENCE_GZIP="' + encoded + '";\n')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("debug", "release"), default="release")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--seeds", type=int, default=0, help="0 for the quick suite, 2–100 for a full study")
    parser.add_argument("--resume", type=Path, help="continue a matching campaign directory")
    parser.add_argument("--archive-previous", type=Path, help="compact an older idle campaign after success")
    args = parser.parse_args()
    if args.jobs < 1 or (args.seeds != 0 and not 2 <= args.seeds <= 100):
        parser.error("Use positive jobs and either zero or 2–100 seeds")
    output = campaign.ROOT / "out"
    output.mkdir(exist_ok=True)
    root = args.resume.resolve() if args.resume else Path(tempfile.mkdtemp(prefix="resilience-", dir=output))
    print(root, flush=True)
    runs = list(campaign.matrix(args.seeds))
    campaign.launch(root, args.mode, runs, args.jobs)
    rows = summarize(root, args.seeds)
    seconds = [json.loads((root / row["name"] / "execution.json").read_text())["seconds"] for row in rows]
    print(f"Passed {len(rows)} runs, median elapsed {median(seconds):.3f} s per simulation")
    if args.archive_previous:
        old = args.archive_previous.resolve()
        previous = json.loads((old / "manifest.json").read_text())
        if (old == root or old in root.parents or root in old.parents or not (old / "comparison.csv").is_file()
                or previous["mode"] != args.mode or previous["runs"] != list(map(campaign.name, runs))):
            parser.error("Select a different completed campaign with the same run list")
        subprocess.run([campaign.ROOT / "_scripts/cleanup-outputs", "--apply", old.relative_to(campaign.ROOT)],
                       cwd=campaign.ROOT, check=True)


if __name__ == "__main__":
    main()
