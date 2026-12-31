# SPDX-License-Identifier: LGPL-3.0-or-later
"""Separate common receive slots, exceptional selection and RRC transitions."""
import argparse

from check_pool_rrc import FIRST, LAST4, serving
from check_pool_transition import rejected
from check_sidelink import require, run, select


# SIB12-r16 segments carrying one sl-RxPool (4 and 8), normal pool 1 (4)
# and exceptional pool 2 (8). Residues refer to a ten-slot time bitmap.
PREFIX = "0016400010000002660ae021e0"
SUFFIX = "063d090000008081c002200842400000202070008011848000004040e0001000"


# Only the receive bitmap changes to residue 6 in the next SIB12.
RX6 = "063d090000008081c000800842400000202070008011848000004040e0001000"
# Dedicated normal pool (6) with sl-UE-SelectedConfig-r16 setup.
SETUP = "41014401140a0200440000002660ae02128884240000020207000200"


def check(mode):
    steps = [
        (200, serving(1, 2), "idle", "blocked"),
        (210, f"sib12 1 2 {FIRST}", "idle", "blocked"),
        (220, f"sib12 1 2 {LAST4}", "idle", "common"),
        (230, "sensing unavailable", "idle", "blocked"),
        (240, "sensing available", "idle", "common"),
        (250, serving(1), "idle", "blocked"),
        (260, f"sib12 1 3 {PREFIX}", "idle", "blocked"),
        (270, f"sib12 1 3 {SUFFIX}", "idle", "common"),
        (360, "sensing unavailable", "idle", "exceptional"),
        (460, "connection establish", "establishing", "exceptional"),
        (560, "sensing available", "establishing", "common"),
        (660, f"rrc 1 {SETUP}", "connected", "dedicated"),
        (760, "sensing unavailable", "connected", "exceptional"),
        (860, "sensing available", "connected", "dedicated"),
        (960, "connection suspend", "inactive", "common"),
        (975, "sensing unavailable", "inactive", "exceptional"),
        (990, "connection resume", "resuming", "exceptional"),
        (1060, "connection reject", "inactive", "exceptional"),
        (1070, "sensing available", "inactive", "common"),
        (1160, "connection resume", "resuming", "common"),
        (1170, f"rrc 1 {SETUP}", "connected", "dedicated"),
        (1240, serving(1, 4), "connected", "dedicated"),
        (1250, f"sib12 1 4 {PREFIX}", "connected", "dedicated"),
        (1260, f"sib12 1 4 {RX6}", "connected", "dedicated"),
        (1360, "connection release", "idle", "common"),
    ]
    script = "".join(
        f"<set-param t='{ms}ms' module='pool' par='networkObservation' value='{event}'/>"
        for ms, event, *_ in steps
    )
    events = run(mode, "Pc5", [
        "--*.hasPoolScenario=true", "--*.front.brake.brakeTime=310ms",
        "--*.front.brake.duration=2s", "--*.front.brake.repetitionInterval=100ms", "--*.front.brake.repetitionDuration=1200ms",
        '--*.pool.poolSource="network"', "--*.pool.frequency=5900MHz",
        "--*.pool.sourcePreference=0", "--*.pool.selectionEndSlots=9",
        f'--*.poolScenario.script=xml("<script>{script}</script>")',
    ], 1480)
    def receive_map(ms):
        if ms < 270 or 1240 <= ms < 1260:
            return "shared"
        return "0000100010" if ms < 1240 else "0000001000"

    reports = select(events, "coverage")
    maps = {"blocked": "-", "common": "0000100000", "dedicated": "0000001000",
            "exceptional": "0000000010"}
    require([(r["time"], r["connection"], r["source"], r["bitmap"], r["rxBitmap"]) for r in reports] ==
            [(ms / 1000, state, source, maps[source], receive_map(ms))
             for ms, _, state, source in steps], reports)
    slots = [314, 418, 518, 614, 716, 818, 916, 1018, 1114, 1216, 1316, 1414]
    missed = {716, 916, 1216, 1414}
    filters = [e for e in events if e["kind"] in ("filter", "exceptional") and e["tx"] == "source"]
    choices = select(events, "selected", tx="source")
    attempts = select(events, "attempt", tx="source")
    receptions = select(events, "receive", tx="source", rx="destination")
    deliveries = select(events, "delivered", tx="source", rx="destination")
    drops = select(events, "drop", tx="source")
    require(len(filters) == len(choices) == len(attempts) == len(receptions) == len(slots), events)
    require(len({e["tree"] for e in choices}) == len(slots), choices)
    require([(e["physical"], e["tree"], e["time"]) for e in deliveries] ==
            [(str(s), c["tree"], (s + 1) / 1000) for s, c in zip(slots, choices) if s not in missed], deliveries)
    require([(e["time"], e["reason"], e["tree"]) for e in drops] ==
            [((s + 1) / 1000, "noDelivery", c["tree"]) for s, c in zip(slots, choices) if s in missed], drops)
    exceptional = []
    for i, slot in enumerate(slots):
        report, choice, attempt, rx = filters[i], choices[i], attempts[i], receptions[i]
        random = slot % 10 == 8
        require(report["time"] == choice["time"] == (310 + i * 100) / 1000, report)
        require(report["kind"] == ("exceptional" if random else "filter"), report)
        require(report["pairs"] == [f"{slot}:0", f"{slot}:1"], report)
        require(choice["tree"] == attempt["tree"] == rx["tree"], events)
        require(choice["physical"] == attempt["physical"] == rx["physical"] == str(slot), events)
        require(choice["subchannel"] == attempt["subchannel"] == rx["subchannel"] in ("0", "1"), events)
        require(attempt["time"] == rx["time"] == (slot + 1) / 1000, events)
        require(rx["monitored"] == rx["control"] == rx["secondStage"] == rx["data"] ==
                ("0" if slot in missed else "1"), rx)
        if random:
            exceptional.append(choice["subchannel"])
            require(attempt["remaining"] == "0", attempt)
        else:
            require(choice["subchannel"] == "0", choice)
    require(set(exceptional) == {"0", "1"}, exceptional)
    print(f"PASS receive pools and exceptional selection slots={slots} subchannels={exceptional}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("debug", "release"), default="release")
    mode = parser.parse_args().mode
    check(mode)
    invalid = (f"<set-param t='240ms' module='pool' par='networkObservation' value='{serving(1)}'/>"
               "<set-param t='250ms' module='pool' par='networkObservation' value='connection resume'/>")
    rejected(mode, ['--*.pool.poolSource="network"', f'--*.poolScenario.script=xml("<script>{invalid}</script>")'],
             "Invalid Mode 2 connection transition")
