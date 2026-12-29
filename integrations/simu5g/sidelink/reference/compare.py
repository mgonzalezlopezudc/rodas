# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the 5G-LENA selector on the sensing inputs of two RODAS braking runs."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from replay import CYCLE_SLOTS, collect, pool_grid, require


def compare(binary, path, bitmap, threshold, packet_delay_budget_ms):
    events = collect(path)
    now = 810
    (observed, candidates), = [
        entry
        for entry in events["filter"]
        if entry[0]["tx"] == "source" and entry[0]["now"] == str(now) and entry[0]["reevaluation"] == "0"
    ]
    first, last = (int(observed[field]) for field in ("windowStart", "windowEnd"))
    sense_start, sense_end = (int(observed[field]) for field in ("senseStart", "senseEnd"))
    t0, tproc0 = now - sense_start, now - sense_end
    repetitions = int(observed["repetitions"])
    (pool, _), = events["pool"]
    subchannels = int(pool["subchannels"])
    require(subchannels == 2, "expected two subchannels")
    offsets = set(pool_grid(bitmap, ()))
    initial = [
        (slot, subchannel)
        for slot in range(first, last + 1)
        if slot % CYCLE_SLOTS in offsets
        for subchannel in range(subchannels)
    ]
    require(len(initial) == int(observed["total"]), "RODAS grid size differs from the profile")

    records = [f"{bitmap} {now} {first - now} {last - now} {packet_delay_budget_ms} {repetitions} {threshold} 3"]
    sensing = []
    history = []
    for event, _ in events["receive"]:
        slot = int(event["physical"])
        if (
            event["rx"] == "source"
            and event["control"] == "1"
            and event["attempt"] == "0"
            and slot < now
        ):
            sensing.append((slot, int(event["subchannel"]), float(event["rsrpDbm"])))
    for event, _ in events["unmonitored"]:
        slot = int(event["physical"])
        if event["station"] == "source" and slot < now:
            history.append(slot)
    records.extend(f"sci {slot} {subchannel} 3 {rsrp:g}" for slot, subchannel, rsrp in sorted(sensing))
    records.extend(f"tx {slot}" for slot in sorted(history))
    output = subprocess.run(
        [str(binary.resolve())], input="\n".join(records) + "\n", text=True, stdout=subprocess.PIPE, check=True
    ).stdout
    reference = {"report": [], "initial": [], "candidate": [], "sci": [], "tx": []}
    for line in output.splitlines():
        label, *values = line.split()
        reference[label].append(tuple(map(int, values)))
    expected_report = (
        now,
        t0,
        tproc0,
        first - now,
        last - now,
        int(observed["total"]),
        int(observed["resetMissed"]),
        int(observed["thresholdIncreaseDb"]),
        int(observed["remaining"]),
    )
    require(reference["report"] == [expected_report], f"selection summary differs for {path}\n{output}")
    require(reference["initial"] == initial, f"initial candidate identities differ for {path}")
    require(reference["candidate"] == candidates, f"retained candidate identities differ for {path}")
    expected_sensing = [entry for entry in sorted(sensing) if sense_start <= entry[0] < sense_end]
    expected_history = sorted(slot for slot in history if sense_start <= slot < sense_end)
    require(reference["sci"] == [entry[:2] for entry in expected_sensing], f"retained SCI differs for {path}")
    require(reference["tx"] == [(slot,) for slot in expected_history], f"retained transmit history differs for {path}")
    return {
        "selection_slot": now,
        "bitmap": bitmap,
        "selection_window": [first, last],
        "sensing_window": [sense_start, sense_end],
        "reselection_count": repetitions,
        "sensed_slot_subchannel_rsrp_dbm": expected_sensing,
        "unmonitored_slots": expected_history,
        "initial_count": len(initial),
        "retained_count": len(candidates),
        "removed_slot_subchannel": sorted(set(initial) - set(candidates)),
        "retained_slot_subchannel": candidates,
        "history_reset": bool(expected_report[-3]),
        "threshold_increase_db": expected_report[-2],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, help="compiled 5G-LENA candidate driver")
    parser.add_argument("sensing", type=Path, help="RODAS decoded-SCI trace")
    parser.add_argument("history", type=Path, help="RODAS self-transmit history trace")
    args = parser.parse_args()
    results = {
        "decoded_sci": compare(args.binary, args.sensing, "1000", -128, 70),
        "self_transmit_history": compare(args.binary, args.history, "1", -90, 50),
    }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
