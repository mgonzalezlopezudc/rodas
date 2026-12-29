# SPDX-License-Identifier: LGPL-3.0-or-later
"""Export the recorded Phase 8 runs for the interactive comparison.

Usage: python3 showcases/automotive/prediction/export.py out/prediction-release
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
CHECK = ROOT / "examples/automotive/resilience/check.py"
sys.path.insert(0, str(CHECK.parent))
spec = importlib.util.spec_from_file_location("resilience_check", CHECK)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RUNS = [("Repeat", "legacy", 0), ("Repeat", "kalman", 0), ("Repeat", "swept", 0),
        ("NoisyGap", "kalman", 12), ("NoisyGap", "swept", 12),
        ("NearMiss", "kalman", 12), ("NearMiss", "swept", 12),
        ("NearMiss", "kalman", 17), ("NearMiss", "swept", 17)]


def export(root):
    cases = []
    for run in RUNS:
        row, replay, _ = check.inspect(root, run)
        folder = root / check.campaign.name(run)
        envelopes = []
        for line in (folder / "run.log").read_text().splitlines():
            parts = line.split("|")
            if len(parts) != 3 or not parts[2].startswith("Envelope "):
                continue
            values = parts[2].split()[1:]
            if len(values) != 9:
                raise ValueError(f"Invalid envelope: {line}")
            envelopes.append([float(parts[0]), *map(float, values)])
        if run[1] == "swept" and not envelopes:
            raise ValueError(f"No envelopes in {folder}")
        replay["envelopes"] = envelopes
        cases.append(replay)
    payload = json.dumps({"cases": cases}, separators=(",", ":"), allow_nan=False)
    (Path(__file__).parent / "data.js").write_text("window.PREDICTION=" + payload + ";\n")
    print(f"Exported {len(cases)} recorded runs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    export(parser.parse_args().root.resolve())
