# SPDX-License-Identifier: LGPL-3.0-or-later
"""Extract the roadside cutoff experiment's measured event times."""

from measurements import vectors

CONFIGS = (
    "LocalOnly", "RoadsideContinuous", "Cut3500", "Cut3600", "Cut3700",
    "Cut3800", "Cut3900", "Cut4000", "Cut4001", "Cut4100",
)


def rows(config, directory):
    data = vectors(directory, 'module =~ "PedestrianCrossing.*.perception"')

    def series(station, signal):
        return data[(f"PedestrianCrossing.{station}.perception", f"{signal}:vector")]

    def first(samples):
        return round(samples[0][0], 9) if samples else ""

    def last(samples):
        return round(samples[-1][0], 9) if samples else ""

    samples = series("roadside", "observed")
    received = series("car", "received")
    brake = series("car", "brake")
    speed = series("car", "speed")
    if not speed or any(abs((b[0] - a[0]) - 0.1) > 1e-8 for a, b in zip(speed, speed[1:])):
        raise ValueError(f"{config}: speed samples are not on the 100 ms grid")
    cutoff = int(config[3:]) / 1000 if config.startswith("Cut") else ""
    return [{
        "Configuration": config,
        "Radio accepted": "no" if config == "LocalOnly" else "yes",
        "Sensor cutoff (s)": cutoff,
        "First roadside sample (s)": first(samples),
        "Last roadside sample (s)": last(samples),
        "Roadside samples": len(samples),
        "First car radio reception (s)": first(received),
        "Last car radio reception (s)": last(received),
        "Car radio reports received": len(received),
        "First car local observation (s)": first(series("car", "observed")),
        "Warning (s)": first(series("car", "risk")),
        "Stop request (s)": first([(t, v) for t, v in brake if v == 1]),
        "Stop release (s)": first([(t, v) for t, v in brake if v == 0]),
        "First speed sample (s)": first(speed),
        "Car speed samples at 100 ms (m/s)": " ".join(f"{v:.6f}" for _, v in speed),
    }]
