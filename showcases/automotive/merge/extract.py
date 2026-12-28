# SPDX-License-Identifier: LGPL-3.0-or-later
"""Extract the recorded merge trajectories and decision events for the replay."""

from pathlib import Path

CASES = ("Control", "NearLow", "NearHigh")


def extract(case, vectors, folder):
    """Return one run's observed samples; ``folder`` contains its scalar file."""
    if case not in CASES:
        raise ValueError(f"Unknown merge case: {case}")
    scalar_files = list(Path(folder).glob("*.sca"))
    if len(scalar_files) != 1:
        raise ValueError(f"Expected one scalar file in {folder}, got {len(scalar_files)}")
    scalar = {}
    parameters = {}
    for line in scalar_files[0].read_text().splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[0] == "scalar":
            scalar[parts[1], parts[2]] = float(parts[3])
        elif len(parts) == 4 and parts[0] == "par":
            parameters[parts[1], parts[2]] = parts[3]

    network = "MergeShowcase"
    cars = {}
    milestones = []
    for car, label in (("main", "Mainline"), ("ramp", "Ramp")):
        module = f"{network}.{car}"
        xs = vectors[module, "coordX"]
        ys = vectors[module, "coordY"]
        if len(xs) != len(ys) or any(x[0] != y[0] for x, y in zip(xs, ys)):
            raise ValueError(f"Unmatched coordinate samples for {module}")
        position = [[x[0], x[1], y[1]] for x, y in zip(xs, ys)]
        speed = vectors[f"{module}.advice", "mergeApproachSpeed"]
        # The scalar writes a binary double (e.g. 11.299999999999999),
        # while vector timestamps are decimal. Align on the simulation clock.
        crossing = round(scalar[f"{module}.advice", "mergeCrossing:last"], 12)
        if not position or not speed:
            raise ValueError(f"Missing trajectory for {module}")
        minimum = min(value for _, value in speed)
        cars[car] = {"position": position, "speed": speed, "crossing_s": crossing,
                     "min_speed_mps": minimum}
        milestones.append({"time_s": crossing, "kind": "crossing", "label": f"{label} crosses"})
        stopped = next((t for t, value in speed if value <= 1e-9), None)
        if stopped is not None:
            milestones.append({"time_s": stopped, "kind": "stop", "label": f"{label} stops"})

    advice = f"{network}.main.advice"
    targets = vectors[advice, "mergeTarget"]
    received = vectors[advice, "mergeCamAge"]
    if not received:
        raise ValueError("Missing accepted mainline CAM observations")
    if targets:
        milestones.append({"time_s": targets[0][0], "kind": "cap", "label": "First speed cap"})
        withdrawal = next((t for t, value in targets if value < 0), None)
        if withdrawal is not None:
            milestones.append({"time_s": withdrawal, "kind": "withdrawal", "label": "Speed cap withdrawn"})
    gap = float(parameters[advice, "targetGap"].removesuffix("s"))
    return {"case": case, "target_gap_s": None if case == "Control" else gap,
            "cars": cars, "targets": targets, "received_cams": received,
            "milestones": sorted(milestones, key=lambda event: event["time_s"])}
