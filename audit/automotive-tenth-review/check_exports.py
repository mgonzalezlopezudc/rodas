# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare cached, forced and repaired CSV exports on private copies of completed runs."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(kind, source):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / kind
        shutil.copytree(source, folder)
        if kind == "platform":
            command = ["examples/automotive/platform/check.py", "--reuse", "--results", folder]
            tables = [folder / "observations.csv"]
            reports = [folder / "summary.csv"]
        else:
            command = ["showcases/wireless/itsg5/replay/replay.py", "--reuse", folder]
            tables = sorted(folder.glob("*.csv"))
            reports = [folder / "replay.html", folder / "benchmark.md"]
            if len(tables) != 4:
                raise ValueError(f"Expected four replay tables, found {tables}")
        expected = {p.name: digest(p) for p in tables + reports}
        # Parallel scavetool exports can permute whole CSV rows. Preserve
        # multiplicity and every field, including the ordered vector samples.
        def rows():
            with tables[0].open(newline="") as stream:
                reader = csv.reader(stream)
                return next(reader), sorted(reader)

        original = rows() if kind == "platform" else None
        measurements = {}
        snapshots = {}
        for case in ("fresh", "cached", "corrupted", "reused_after_repair"):
            if case == "fresh":
                for p in tables:
                    p.with_suffix(".csv.json").unlink(missing_ok=True)
            elif case == "corrupted":
                for p in tables:
                    with p.open("ab") as stream:
                        stream.write(b"altered table\n")
            for p in reports:
                p.unlink()
            stamps = [p.stat().st_ino for p in tables]
            start = time.perf_counter()
            result = subprocess.run([sys.executable, *command], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            measurements[case] = time.perf_counter() - start
            if result.returncode:
                raise RuntimeError(result.stdout)
            for p, inode in zip(tables, stamps, strict=True):
                if (p.stat().st_ino != inode) != (case in ("fresh", "corrupted")):
                    raise ValueError(f"{case}: unexpected replacement behavior for {p.name}")
                if json.loads(p.with_suffix(".csv.json").read_text())["sha256"] != digest(p):
                    raise ValueError(f"Receipt mismatch for {p.name}")
            current = {p.name: digest(p) for p in tables + reports}
            if original is not None and rows() != original:
                raise ValueError(f"Platform records changed in {case}")
            if any(expected[p.name] != current[p.name] for p in (reports if original else tables + reports)):
                raise ValueError(f"Output mismatch in {case}")
            if case in ("cached", "reused_after_repair") and current != previous:
                raise ValueError(f"Cache altered bytes in {case}")
            snapshots[case] = previous = current
        return dict(original=expected, sha256=snapshots, elapsed_seconds=measurements)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("platform", "replay"))
    parser.add_argument("recordings", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.kind, args.recordings), indent=2))
