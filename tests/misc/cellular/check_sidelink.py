# SPDX-License-Identifier: LGPL-3.0-or-later
"""Mode 2 selection, late checks and feedback at the simulated pool boundary."""
import argparse
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def run(mode, config, options, limit=850):
    with tempfile.TemporaryDirectory() as folder:
        result = subprocess.run([
            ROOT / "bin/rodas", f"--{mode}", "--simu5g", "-u", "Cmdenv", "-c", config, "-r", "0",
            f"--result-dir={folder}", "--cmdenv-express-mode=false", "--*.numUe=0",
            f"--sim-time-limit={limit}ms", *options,
        ], cwd=ROOT / "integrations/simu5g/examples/braking", stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True)
    require(result.returncode == 0 and "Simulation time limit reached" in result.stdout, result.stdout[-2000:])
    events = []
    for line in result.stdout.splitlines():
        if "|CellularBraking.pool|mode2 " in line:
            time, _, record = line.split("|", 2)
            _, kind, *items = record.split()
            fields = dict(item.split("=", 1) for item in items if "=" in item)
            events.append(dict(fields, time=float(time), kind=kind, pairs=[i for i in items if ":" in i]))
    return events


def select(events, kind, **match):
    return [e for e in events if e["kind"] == kind and all(e[k] == v for k, v in match.items())]


def irregular(mode, mu, priority):
    scale = 2 ** mu
    table = [-80] * 64
    table[16] = -90
    events = run(mode, "Pc5Collision", [
        "--*.middle.brake.brakeTime=710ms", '--*.pool.poolBitmap="11001"',
        f"--*.pool.numerology={mu}", f"--*.pool.competitorPriority={priority}",
        f"--*.pool.retainedPercent={20 + 15 * mu}", f"--*.pool.selectionEndSlots={12 * scale}",
        f"--*.pool.sensingProcessingSlots={2 if mu == 2 else 1}",
        '--*.pool.rsrpThresholds="' + " ".join(map(str, table)) + '"',
    ])
    report, = select(events, "filter", tx="source")
    slots = [slot for slot in range(810 * scale + 2, 822 * scale + 1) if "11001"[slot % 5] == "1"]
    expected = [f"{s}:{c}" for s in slots for c in (0, 1)]
    require(report["time"] == 0.81 and int(report["total"]) == len(expected), report)
    if priority == 1:
        expected.pop(0)
    require(report["pairs"] == expected and report["thresholdIncreaseDb"] == "0", report)
    attempt, = select(events, "attempt", tx="source")
    delivered, = select(events, "delivered", tx="source", rx="destination")
    require(attempt["physical"] + ":" + attempt["subchannel"] == expected[0], attempt)
    require(delivered["tree"] == attempt["tree"] and delivered["time"] == attempt["time"] ==
            (slots[0] + 1) / (1000 * scale), delivered)
    print("PASS irregular", mu, priority, len(expected))


def late(mode, retained, priority, offset, replace):
    options = [
        "--*.middle.brake.brakeTime=806ms", "--*.pool.sensingProcessingSlots=2",
        "--*.pool.selectionEndSlots=98", "--*.pool.packetDelayBudget=99ms",
        "--*.pool.sourcePreference=192", "--*.pool.sourcePriority=3",
        f"--*.pool.lateCheckSlots={offset}", f"--*.pool.competitorPriority={priority}",
    ]
    if retained:
        options += ['--*.pool.rsrpThresholds="' + " ".join(["-90 -90 -80 -90 -90 -90 -90 -90"] * 8) + '"',
                    "--*.pool.reservationPeriod=200ms", "--*.pool.competitorReservationPeriod=100ms",
                    "--*.front.brake.brakeTime=610ms", "--*.front.brake.repetitionInterval=200ms",
                    "--*.front.brake.repetitionDuration=300ms", "--*.pool.preemptionEnabled=true"]
    events = run(mode, "Pc5Collision", options, 916)
    heard, = select(events, "receive", tx="competitor", rx="source", physical="808")
    require(heard["control"] == "1" and heard["subchannel"] == "0", heard)
    if retained:
        keep, = select(events, "grant", tx="source", action="keep")
        require(keep["time"] == 0.81, keep)
    reviews = [e for e in select(events, "review", tx="source") if e["time"] >= 0.81]
    expected = [(0.906, str(int(retained)), str(int(replace)))] if offset else []
    require([(e["time"], e["advertised"], e["replace"]) for e in reviews] == expected, reviews)
    choices = [e for e in select(events, "selected", tx="source") if e["time"] >= 0.81]
    require([(e["time"], e["physical"], e["subchannel"]) for e in choices] ==
            [(0.81, "908", "0")] + ([(0.906, "908", "1")] if replace else []), choices)
    attempt, = [e for e in select(events, "attempt", tx="source") if e["time"] >= 0.81]
    require(all(e["tree"] == attempt["tree"] for e in choices) and attempt["time"] == 0.909 and
            attempt["physical"] == "908" and int(attempt["subchannel"]) == int(replace), attempt)
    print("PASS late", retained, priority, offset, replace)


def feedback(mode, bitmap, period, slots):
    events = run(mode, "Pc5Harq", ["--*.middle.brake.brakeTime=710ms", "--*.pool.sourcePreference=0",
                 f'--*.pool.poolBitmap="{bitmap}"', f"--*.pool.feedbackPeriodSlots={period}"])
    attempts = select(events, "attempt", tx="source")
    replies = select(events, "feedback", tx="destination", rx="source")
    require(len(attempts) == len(replies) == 2, (attempts, replies))
    for i, event in enumerate([attempts[0], replies[0], attempts[1], replies[1]]):
        require(event["tree"] == attempts[0]["tree"] and int(event["attempt"]) == i // 2 and
                int(event["physical"]) == slots[i] and event["time"] == (slots[i] + 1) / 1000, event)
    require(all(e["received"] == "0" for e in replies) and
            not select(events, "delivered", tx="source", rx="destination"), replies)
    print("PASS feedback", bitmap, period, slots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    mode = parser.parse_args().mode
    for mu, priority in [(0, 1), (0, 2), (1, 1), (2, 1)]:
        irregular(mode, mu, priority)
    late(mode, False, 1, 0, False)
    late(mode, False, 1, 2, True)
    late(mode, True, 1, 2, True)
    late(mode, True, 4, 2, False)
    feedback(mode, "1", 1, [812, 814, 817, 819])
    feedback(mode, "1", 2, [812, 814, 817, 820])
    feedback(mode, "1000", 1, [812, 820, 824, 832])
    feedback(mode, "11101", 4, [812, 815, 819, 825])
