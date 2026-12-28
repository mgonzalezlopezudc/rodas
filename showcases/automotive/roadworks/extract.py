# SPDX-License-Identifier: LGPL-3.0-or-later
"""Extract the recorded trajectory and milestones for the roadworks replay."""

CASES = ("Before", "After", "SignOnly")


def extract(case, vectors, folder):
    """Return one case's data; times are seconds, positions metres and speeds m/s."""
    if case not in CASES:
        raise ValueError(f"Unknown roadworks case: {case}")
    root = "RoadworksShowcase"
    def samples(module, name):
        return vectors[(f"{root}.{module}", name)]

    def single(module, name):
        rows = samples(module, name)
        if len(rows) != 1:
            raise ValueError(f"{case}: expected one {module}.{name} sample")
        return {"time": rows[0][0], "speed": rows[0][1]}

    sent = samples("sign.advice", "submitted")
    if len(sent) != 4:
        raise ValueError(f"{case}: expected four advice submissions")
    recognition = single("east.physical", "recognized")
    entry = single("east.physical", "entrySpeed")
    limit = samples("east.advice", "activeLimit")
    accepted = samples("east.advice", "accepted")
    milestones = [
        {"time": time, "label": label}
        for (time, _), label in zip(sent, ("Initial advice sent", "Update sent", "Cancellation sent", "Older update replayed"), strict=True)
    ]
    milestones.extend({"time": time, "label": "Radio limit active" if value >= 0 else "Radio limit withdrawn"}
                      for time, value in limit)
    milestones.extend({"time": time, "label": "Cancellation accepted" if value == 1 else "Advice accepted"}
                      for time, value in accepted)
    milestones.extend(({"time": recognition["time"], "label": "Physical sign recognized"},
                       {"time": entry["time"], "label": "Roadworks entry"}))
    return {"case": case, "position": samples("east", "coordX"),
            "speed": samples("east.advice", "vehicleSpeed"), "radio_limit": limit,
            "send_time": sent[0][0], "recognition": recognition, "entry": entry,
            "milestones": sorted(milestones, key=lambda event: event["time"])}
