# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check common Mode 2 resources under changing decoded cell observations."""
import argparse

from check_sidelink import require, run, select


def check(mode):
    # Each scan replaces the detected set. Frequencies are in Hz.
    pre, cross, local = "0010000000", "0000100000", "0000001000"
    steps = [
        # time, input, in coverage, provider, tag, usable map
        (260, "scan 1 5900000000 0 3 5800000000 1", 0, 0, -1, pre),
        (330, "scan 1 5900000000 1 3 5800000000 1", 1, 0, -1, None),
        (340, "scan 1 5900000000 0 3 5900000000 1", 0, 0, -1, None),
        (350, "scan 1 5900000000 2 3 5900000000 1", 1, 1, 1, None),
        (360, "scan 1 5900000000 2 0 5900000000 1", 0, 0, -1, None),
        (460, "scan 2 3500000000 1 1 5900000000 3", 0, 2, 3, None),
        (470, "segment 2 3 0 0 00100", 0, 2, 3, None),
        (480, "scan 2 3500000000 1 1 5900000000 4", 0, 2, 4, None),
        (490, "segment 2 4 1 1 00000", 0, 2, 4, None),
        (495, "segment 2 3 0 0 00100", 0, 2, 4, None),
        (500, "segment 1 4 0 0 00100", 0, 2, 4, None),
        (560, "segment 2 4 0 0 00001", 0, 2, 4, cross),
        (660, "scan 2 3500000000 1 1 5900000000 4 1 5900000000 2 1 5900000000 4", 1, 1, 4, None),
        (670, "segment 1 4 0 0 00000", 1, 1, 4, None),
        (760, "segment 1 4 1 1 01000", 1, 1, 4, local),
        (860, "scan", 0, 0, -1, pre),
    ]
    script = "".join(
        f"<set-param t='{ms}ms' module='pool' par='networkObservation' value='{event}'/>"
        for ms, event, *_ in steps
    )
    events = run(mode, "Pc5", [
        "--*.hasPoolScenario=true", "--*.front.brake.brakeTime=310ms",
        "--*.front.brake.repetitionInterval=100ms", "--*.front.brake.repetitionDuration=700ms",
        '--*.pool.poolSource="network"', f'--*.pool.poolBitmap="{pre}"', "--*.pool.frequency=5900MHz",
        "--*.pool.sourcePreference=0", "--*.pool.selectionEndSlots=9",
        f'--*.poolScenario.script=xml("<script>{script}</script>")',
    ], 980)
    reports = select(events, "coverage")
    require(len(reports) == len(steps), reports)
    for (ms, _, covered, cell, tag, bitmap), report in zip(steps, reports):
        source = "blocked" if bitmap is None else "preconfigured" if bitmap == pre else "common"
        require(report["time"] == ms / 1000 and report["covered"] == str(covered)
                and report["cell"] == str(cell) and report["tag"] == str(tag)
                and report["source"] == source and report["bitmap"] == (bitmap or "-"), report)
    drops = select(events, "drop", tx="source")
    require([(e["time"], e["reason"]) for e in drops] ==
            [(t, "noNetworkPool") for t in (0.410, 0.510, 0.710)], drops)
    filters = select(events, "filter", tx="source")
    choices = select(events, "selected", tx="source")
    attempts = select(events, "attempt", tx="source")
    deliveries = select(events, "delivered", tx="source", rx="destination")
    require(len(filters) == len(choices) == len(attempts) == len(deliveries) == 4, events)
    require(len({e["tree"] for e in choices + drops}) == 7, events)
    for i, (request, slot) in enumerate([(310, 312), (610, 614), (810, 816), (910, 912)]):
        report, choice, attempt, delivery = filters[i], choices[i], attempts[i], deliveries[i]
        require(report["time"] == choice["time"] == request / 1000, report)
        require(report["pairs"] == [f"{slot}:0", f"{slot}:1"], report)
        require(choice["tree"] == attempt["tree"] == delivery["tree"], events)
        require(choice["physical"] == attempt["physical"] == delivery["physical"] == str(slot), events)
        require(attempt["time"] == delivery["time"] == (slot + 1) / 1000, events)
    print("PASS Mode 2 coverage, segment replacement and slots 312 614 816 912")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("debug", "release"), default="release")
    check(parser.parse_args().mode)
