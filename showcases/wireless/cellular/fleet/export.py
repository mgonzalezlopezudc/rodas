#!/usr/bin/env python3
"""Build the offline replay for the urban 100-car, four-period experiment."""

import argparse
import csv
import hashlib
import json
from pathlib import Path


def checked_csv(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Trace does not match trial.json: {path}")
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def export(folder):
    trial = json.loads((folder / "trial.json").read_text())
    if (trial["scenario"], trial["cars"], trial["periods"]) != ("urban", 100, 4):
        raise ValueError("The illustration uses the urban four-approach layout with 100 cars and four periods")
    positions = {}
    packets = {}
    for row in checked_csv(folder / "mobility.csv", trial["inputs"]["mobility.csv"]):
        cars = positions.setdefault(int(row["time_ms"]), {})
        cars[int(row["id"])] = [float(row[k]) for k in ("x_m", "y_m", "speed_mps")]
    frames = [[positions[t][car] for car in range(100)] for t in range(0, 1201, 100)]
    for row in checked_csv(folder / "traffic.csv", trial["inputs"]["traffic.csv"]):
        packets[int(row["seq"])] = {
            "time": int(row["time_ms"]), "src": int(row["src"]), "dst": int(row["dst"]),
            "bytes": int(row["bytes"]), "kind": row["kind"], "attempts": [],
            "G5": {}, "MEC": {}, "Uu": {},
        }
    if sorted(packets) != list(range(1, 401)):
        raise ValueError("Expected 400 unique offers numbered 1 to 400")
    for path in ("G5", "MEC", "Uu", "PC5"):
        events = checked_csv(folder / path / "events.csv", trial["runs"][path]["sha256"])
        for row in events:
            packet = packets[int(row["seq"])]
            time = float(row["time_ms"])
            if not packet["time"] <= time <= 1200:
                raise ValueError(f"Unexpected {path} event time: {row}")
            if path == "PC5":
                if time * 2 != int(row["slot"]) + 1 or not 0 <= int(row["subchannel"]) < 5:
                    raise ValueError(f"Expected 0.5 ms PC5 slots with five subchannels: {row}")
                packet["attempts"].append({
                    k: v if k in ("reason", "condition", "status") else float(v) if v else None
                    for k, v in row.items()
                })
            else:
                event = row["event"]
                if event == "offer" and (time != packet["time"] or int(row["node"]) != packet["src"]):
                    raise ValueError(f"Unmatched {path} offer: {row}")
                if event == "delivered" and int(row["node"]) != packet["dst"]:
                    raise ValueError(f"Wrong observer: {row}")
                packet[path].setdefault(event, time)
    for seq, packet in packets.items():
        if any("offer" not in packet[path] for path in ("G5", "MEC", "Uu")):
            raise ValueError(f"Missing offer for message {seq}")
        if sum(a["status"] in ("delivered", "lost") for a in packet["attempts"]) != 1:
            raise ValueError(f"Missing or ambiguous PC5 outcome for message {seq}")
    return {"trial": trial, "frames": frames, "packets": packets}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("data.js"))
    args = parser.parse_args()
    args.output.write_text("window.FLEET = " + json.dumps(export(args.trial), separators=(",", ":"), allow_nan=False) + ";\n")
