# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the After dark comparisons in a fresh directory and export the replay data."""

import argparse
import csv
from pathlib import Path
import subprocess
import tempfile

from airtime import extract as airtime
from blindspot import extract as blindspot
from doorknock import extract as doorknock

HERE = Path(__file__).resolve().parent
SHOWCASES = {"doorknock": doorknock, "blindspot": blindspot, "airtime": airtime}


def run(name, config, directory):
    directory.mkdir(parents=True)
    command = [
        "rodas", "--release", "-u", "Cmdenv", "-c", config, "-r", "0",
        f"--result-dir={directory}", f"--output-vector-file={directory}/run.vec",
        f"--output-scalar-file={directory}/run.sca",
    ]
    log = directory / "run.log"
    print(f"Running {name}/{config}", flush=True)
    with log.open("w") as stream:
        process = subprocess.run(command, cwd=HERE / name, stdout=stream, stderr=subprocess.STDOUT)
    if process.returncode or "Simulation time limit reached" not in log.read_text():
        raise RuntimeError(f"Run did not reach its time limit. See {log}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("showcase", nargs="?", choices=SHOWCASES, help="default: run all three")
    args = parser.parse_args()
    output = HERE.parents[2] / "out"
    output.mkdir(exist_ok=True)
    results = Path(tempfile.mkdtemp(prefix="afterdark-", dir=output))
    print(results, flush=True)
    for name in [args.showcase] if args.showcase else SHOWCASES:
        experiment = SHOWCASES[name]
        rows = []
        for config in experiment.CONFIGS:
            directory = results / name / config
            run(name, config, directory)
            rows.extend(experiment.rows(config, directory))
        target = results / f"{name}.csv"
        with target.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        print(target)


if __name__ == "__main__":
    main()
