# SPDX-License-Identifier: LGPL-3.0-or-later
"""Observe Mode 2 pool continuity during scripted configuration acquisition."""
import argparse
import subprocess
import tempfile

from check_sidelink import ROOT, require, run, select


def scenario(steps):
    actions = "".join(
        f"<set-param t='{ms}ms' module='pool' par='poolSource' value='{source}'/>"
        for ms, source in steps
    )
    return f'--*.poolScenario.script=xml("<script>{actions}</script>")'


BASE = [
    "--*.hasPoolScenario=true", "--*.front.brake.brakeTime=310ms",
    "--*.front.brake.repetitionInterval=100ms", "--*.front.brake.repetitionDuration=700ms",
    '--*.pool.poolBitmap="0010000000"', '--*.pool.commonPoolBitmap="0000100000"',
    '--*.pool.dedicatedPoolBitmap="0000001000"', "--*.pool.sourcePreference=0",
    "--*.pool.reselectionCounter=10", "--*.pool.selectionEndSlots=9",
]


def check(mode):
    steps = [(360, "acquiring"), (460, "common"), (560, "acquiring"),
             (660, "dedicated"), (760, "acquiring"), (860, "preconfigured")]
    events = run(mode, "Pc5", BASE + [scenario(steps)], 980)
    slots = [312, 412, 514, 614, 716, 816, 912]
    patterns = ["0010000000", "0000100000", "0000100000",
                "0000001000", "0000001000", "0010000000"]
    changes = [(e["time"], e["source"], e["bitmap"]) for e in select(events, "poolSource")]
    require(changes == [(t / 1000, s, b) for (t, s), b in zip(steps, patterns)], changes)
    filters = select(events, "filter", tx="source")
    choices = select(events, "selected", tx="source")
    attempts = select(events, "attempt", tx="source")
    deliveries = select(events, "delivered", tx="source", rx="destination")
    require(len(filters) == len(choices) == len(attempts) == len(deliveries) == len(slots), events)
    require(not select(events, "drop", tx="source"), events)
    require(len({e["tree"] for e in choices}) == len(slots), choices)
    for i, slot in enumerate(slots):
        report, choice, attempt, delivery = filters[i], choices[i], attempts[i], deliveries[i]
        require(report["time"] == choice["time"] == (310 + 100 * i) / 1000, report)
        require(report["pairs"] == [f"{slot}:0", f"{slot}:1"], report)
        # With a ten-period grant, acquisition preserves the prior reservation.
        # Applying a disjoint bitmap must start a fresh selection.
        require(int(report["reevaluation"]) == i % 2, report)
        require(int(attempt["remaining"]) == 9 - i % 2, attempt)
        require(choice["tree"] == attempt["tree"] == delivery["tree"], (choice, attempt, delivery))
        require(choice["physical"] == attempt["physical"] == delivery["physical"] == str(slot), attempt)
        require(choice["subchannel"] == attempt["subchannel"] == "0", attempt)
        require(attempt["time"] == delivery["time"] == (slot + 1) / 1000, delivery)
    print(f"PASS Mode 2 acquisition and replacement slots={slots}", flush=True)


def after_reselection(mode):
    # The source moves its attempt one slot earlier. Switch after delivery
    # but before the original slot would have finished.
    events = run(mode, "Pc5Collision", [
        "--*.middle.brake.brakeTime=806ms", "--*.pool.sensingProcessingSlots=2",
        "--*.pool.selectionEndSlots=98", "--*.pool.packetDelayBudget=99ms",
        "--*.pool.sourcePreference=192", "--*.pool.sourcePriority=3",
        "--*.pool.lateCheckSlots=4", "--*.pool.competitorPriority=1",
        "--*.hasPoolScenario=true", '--*.pool.commonPoolBitmap="0101010101"',
        scenario([(908.5, "common")]),
    ], 916)
    choices = select(events, "selected", tx="source")
    require([(e["time"], e["physical"]) for e in choices] == [(0.810, "908"), (0.904, "907")], choices)
    attempt, = select(events, "attempt", tx="source")
    delivery, = select(events, "delivered", tx="source", rx="destination")
    require(choices[0]["tree"] == choices[1]["tree"] == attempt["tree"] == delivery["tree"], events)
    require(attempt["physical"] == delivery["physical"] == "907" and
            attempt["time"] == delivery["time"] == 0.908, events)
    change, = select(events, "poolSource")
    require(change["time"] == 0.9085 and change["source"] == "common" and
            change["bitmap"] == "0101010101", change)
    print("PASS pool replacement after reselection from slot 908 to 907", flush=True)


def rejected(mode, options, diagnostic):
    with tempfile.TemporaryDirectory(dir=ROOT / "out") as folder:
        result = subprocess.run([
            ROOT / "bin/rodas", f"--{mode}", "--simu5g", "-u", "Cmdenv", "-c", "Pc5", "-r", "0",
            f"--result-dir={folder}", "--*.numUe=0", "--sim-time-limit=330ms", *BASE, *options,
        ], cwd=ROOT / "integrations/simu5g/examples/braking", stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True)
    require(result.returncode != 0 and diagnostic in result.stdout, result.stdout[-2000:])
    print(f"PASS rejected {diagnostic}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("debug", "release"), default="release")
    mode = parser.parse_args().mode
    (ROOT / "out").mkdir(exist_ok=True)
    check(mode)
    after_reselection(mode)
    rejected(mode, ['--*.pool.poolSource="acquiring"'], "Mode 2 acquisition needs a previously applied pool")
    rejected(mode, [scenario([(300, "unknown")])], "Unknown Mode 2 pool source 'unknown'")
    rejected(mode, [scenario([(311, "common")])], "Cannot replace the Mode 2 pool with scheduled slot work")
