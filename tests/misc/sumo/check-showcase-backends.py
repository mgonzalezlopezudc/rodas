#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare the basic and coverage showcases with their default backend and TraCI."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[3]


def run(directory, network, number, backend, output):
    results = output / f"{network}-{number}-{backend}"
    command = ["rodas", "--release", "-u", "Cmdenv", "-c", "General", "-r", str(number),
               "--cmdenv-express-mode=true", f"--result-dir={results}"]
    if backend == "traci":
        command.append('--*.sumoManager.backend="traci"')
    subprocess.run(command, cwd=ROOT / "showcases" / directory, check=True, stdout=subprocess.DEVNULL)
    scalar_file, = results.glob("*.sca")
    lines = scalar_file.read_text().splitlines()
    # The scalar file quotes the NED string literal, including its quotation marks.
    expected = json.dumps(f'"{backend}"')
    if f"par {network}.sumoManager backend {expected}" not in lines:
        raise ValueError(f"{results.name} did not record the expected backend")
    return results, lines


def coverage(number, backend, output):
    directory, _ = run("wireless/itsg5/coverage", "SumoCoverage", number, backend, output)
    with (directory / f"coverage-{number}.vec").open() as stream:
        rows = [line.split() for line in stream if line.strip()]
    vector_id, = [row[1] for row in rows if row[0] == "vector" and
                  row[2:] == ["SumoCoverage.probe", "receivedPower:vector", "ETV"]]
    samples = [(float(row[2]), float(row[3])) for row in rows if row[0] == vector_id]
    expected_times = [t for t in (0.05, 0.85, 1.65, 2.45) for _ in range(91 * 41)]
    if [t for t, _ in samples] != expected_times:
        raise ValueError(f"Unexpected coverage grid times for {backend} run {number}")
    return samples


def main():
    with TemporaryDirectory() as scratch:
        output = Path(scratch)
        for backend in ("embedded", "traci"):
            _, lines = run("mobility/sumo/basic", "SumoVehicles", 0, backend, output)
            if "scalar SumoVehicles.follow.wlan[0].mac packetReceivedFromLower:count 1" not in lines:
                raise ValueError(f"Expected one MAC reception using {backend}")
        for number in range(4):
            if coverage(number, "embedded", output) != coverage(number, "traci", output):
                raise ValueError(f"Coverage powers differ in run {number}")
        print("Both backends recorded one MAC reception and matched all 59,696 coverage samples.")


if __name__ == "__main__":
    main()
