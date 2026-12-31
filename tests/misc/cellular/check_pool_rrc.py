# SPDX-License-Identifier: LGPL-3.0-or-later
"""Encoded SIB12 assembly, dedicated configuration and area validity."""
import argparse

from check_sidelink import require, run, select


# Unaligned PER, TS 38.331 V16.21.0. Two SIB12-r16 segments split after
# octet 11 of SIB12-IEs. Both maps have the same first segment.
FIRST = "0016400010000002660ae02142"
LAST4 = "06141090000008081c002000"
LAST7 = "06141090000008081c000400"
SETUP = "41014401140200440000002660ae02128884240000020207000200"
RELEASE = "4101440100"


def serving(cell, tag=3, area=42, plmn="00101"):
    return f"serving {plmn} {area} {cell} 5900000000 1 1 5900000000 {tag}"


def check(mode):
    # Code for each expected source and enabled slot residue.
    states = {"P": ("preconfigured", "0010000000"), "X": ("blocked", "-"),
              "C": ("common", "0000100000"), "D": ("dedicated", "0000001000"),
              "N": ("common", "0000000100")}
    steps = [
        (260, serving(1, 2), "X"),
        (265, f"sib12 1 2 {FIRST}", "X"),
        (270, serving(1), "X"),
        (275, f"sib12 1 3 {LAST4}", "X"),
        (360, f"sib12 1 3 {FIRST}", "C"),
        (460, f"rrc 1 {SETUP}", "D"),
        (560, f"rrc 1 {RELEASE}", "C"),
        (660, "scan", "P"),
        (760, serving(2), "C"),
        (860, serving(2, area=43), "X"),
        (865, serving(2), "C"),
        (870, serving(2, plmn="00102"), "X"),
        (875, serving(2), "C"),
        (880, serving(2, 4), "X"),
        (885, f"sib12 2 4 {FIRST}", "X"),
        (890, serving(3, 4), "X"),
        (895, f"sib12 3 4 {LAST7}", "X"),
        (960, f"sib12 3 4 {FIRST}", "N"),
    ]
    script = "".join(
        f"<set-param t='{ms}ms' module='pool' par='networkObservation' value='{event}'/>"
        for ms, event, _ in steps
    )
    events = run(mode, "Pc5", [
        "--*.hasPoolScenario=true", "--*.front.brake.brakeTime=310ms",
        "--*.front.brake.repetitionInterval=100ms", "--*.front.brake.repetitionDuration=800ms",
        '--*.pool.poolSource="network"', '--*.pool.poolBitmap="0010000000"',
        "--*.pool.frequency=5900MHz", "--*.pool.sourcePreference=0", "--*.pool.selectionEndSlots=9",
        f'--*.poolScenario.script=xml("<script>{script}</script>")',
    ], 1080)
    reports = select(events, "coverage")
    require([(r["time"], r["source"], r["bitmap"]) for r in reports] ==
            [(ms / 1000, *states[state]) for ms, _, state in steps], reports)
    drops = select(events, "drop", tx="source")
    require([(e["time"], e["reason"]) for e in drops] ==
            [(0.310, "noNetworkPool"), (0.910, "noNetworkPool")], drops)
    filters = select(events, "filter", tx="source")
    choices = select(events, "selected", tx="source")
    attempts = select(events, "attempt", tx="source")
    deliveries = select(events, "delivered", tx="source", rx="destination")
    slots = [414, 516, 614, 712, 814, 1017]
    require(len(filters) == len(choices) == len(attempts) == len(deliveries) == len(slots), events)
    require(len({e["tree"] for e in choices + drops}) == 8, events)
    for i, slot in enumerate(slots):
        report, choice, attempt, delivery = filters[i], choices[i], attempts[i], deliveries[i]
        require(report["time"] == choice["time"] == (slot // 10 * 10) / 1000, report)
        require(report["pairs"] == [f"{slot}:0", f"{slot}:1"], report)
        require(choice["tree"] == attempt["tree"] == delivery["tree"], events)
        require(choice["physical"] == attempt["physical"] == delivery["physical"] == str(slot), events)
        require(choice["subchannel"] == attempt["subchannel"] == "0", events)
        require(attempt["time"] == delivery["time"] == (slot + 1) / 1000, events)
    print(f"PASS SIB12, dedicated setup/release and area reuse slots={slots}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("debug", "release"), default="release")
    check(parser.parse_args().mode)
