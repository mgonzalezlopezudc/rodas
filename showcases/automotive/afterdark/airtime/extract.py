# SPDX-License-Identifier: LGPL-3.0-or-later
"""Join the two transmitters' choices to each front-car warning and its outcome."""

import re

from measurements import vectors

CONFIGS = ("Visible", "NextSlot", "OtherFrequency", "Hidden", "HalfDuplex")
OUTCOMES = {0: "Received", 1: "Co-channel overlap", 2: "Receiver transmitting", 3: "Out of range"}


def rows(config, directory):
    data = vectors(directory, 'module =~ "**.pool" OR (module =~ "**.rear.denm" AND name =~ "denmReceived:vector*")')

    def pool(name):
        return data["RadioComparison.pool", name + ":vector"]

    # The competing station starts one period early. Match by release time
    # so its initial announcement isn't paired with the first front warning.
    rival = dict(pool("otherResource"))
    reservations = dict(pool("reservation"))
    received = dict(data["RadioComparison.rear.denm", "denmReceived:vector(packetBytes)"])
    submitted = re.findall(r"^([0-9.]+)\|RadioComparison\.front\.denm\|Submitted DENM .*? action=(\d+/\d+)",
                           (directory / "run.log").read_text(), re.MULTILINE)
    actions = {float(t): action for t, action in submitted}
    if not actions or len(actions) != len(pool("resource")):
        raise ValueError(f"Missing warning identifiers in {config}")
    for source, result, overlap in zip(pool("resource"), pool("outcome"), pool("overlap"), strict=True):
        t, resource = source
        end, outcome = result
        if end != overlap[0] or (outcome == 0) != (end in received):
            raise ValueError(f"Unmatched slot or reception in {config} at {end} s")
        yield {
            "Configuration": config,
            "Warning ID": actions[t],
            "Generation time (ms)": round(t * 1000),
            "Source resource": int(resource),
            "Competing resource": int(rival[t]),
            "Reception time (ms)": round(end * 1000, 6) if end in received else "",
            "Outcome": OUTCOMES[outcome],
            "New source reservation": int(reservations[t]) if t in reservations else "",
            "Co-channel overlap": "Yes" if overlap[1] else "No",
        }
