# SPDX-License-Identifier: LGPL-3.0-or-later
"""Recalculate the pool, candidate sets and data-link outcomes in a Mode 2 log."""

import argparse
from collections import Counter, defaultdict
from math import isclose, log10, pi
from pathlib import Path

from candidate_filter import Resource, SensedReservation, filter_candidates

CYCLE_SLOTS = 10_240
STATIONS = ("source", "competitor", "destination")


def pool_grid(bitmap, unavailable, numerology=0):
    # Remove synchronization/TDD slots, then enough evenly spaced entries that
    # the remaining set is an integer number of bitmap repetitions.
    eligible = [slot for slot in range(CYCLE_SLOTS << numerology) if slot not in unavailable]
    remainder = len(eligible) % len(bitmap)
    reserved = {index * len(eligible) // remainder for index in range(remainder)}
    usable = [slot for index, slot in enumerate(eligible) if index not in reserved]
    return tuple(slot for slot, selected in zip(usable, bitmap * (len(usable) // len(bitmap))) if selected == "1")


def collect(path):
    events = defaultdict(list)
    for line in path.read_text().splitlines():
        if "mode2 " not in line:
            continue
        kind, *tokens = line.split("mode2 ", 1)[1].split()
        fields = {}
        resources = []
        for token in tokens:
            if "=" in token:
                key, value = token.split("=", 1)
                fields[key] = value
            elif ":" in token:
                resources.append(tuple(map(int, token.split(":"))))
        events[kind].append((fields, resources))
    return events


def integer(event, field):
    return int(event[field])


def key(event):
    return event["tree"], integer(event, "attempt")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_pool(events, args, offsets):
    cycle_slots = CYCLE_SLOTS << args.numerology
    offset_indices = {offset: index for index, offset in enumerate(offsets)}

    def logical(physical_slot):
        cycle, offset = divmod(physical_slot, cycle_slots)
        return cycle * len(offsets) + offset_indices[offset]

    def physical(logical_slot):
        cycle, index = divmod(logical_slot, len(offsets))
        return cycle * cycle_slots + offsets[index]

    reservations = len(offsets) * args.reservation_ms // CYCLE_SLOTS
    periods = dict.fromkeys(STATIONS, reservations)
    if args.competitor_reservation_ms:
        periods["competitor"] = len(offsets) * args.competitor_reservation_ms // CYCLE_SLOTS
    pool, _ = events["pool"][0]
    require(integer(pool, "cycleSlots") == cycle_slots, "cycle size differs")
    require(integer(pool, "logicalSlots") == len(offsets), "logical pool size differs")
    require(integer(pool, "reservationSlots") == reservations, "logical reservation period differs")
    attempts = {key(attempt): attempt for attempt, _ in events["attempt"]}
    selected = {key(selection): selection for selection, _ in events["selected"]}
    for index, attempt in attempts.items():
        slot = integer(attempt, "physical")
        require(logical(slot) == integer(attempt, "logical"), f"{index} has wrong logical slot")
        require(
            all(attempt[field] == selected[index][field] for field in ("physical", "logical", "subchannel")),
            f"{index} transmission differs from its grant",
        )
    for feedback, _ in events["feedback"]:
        attempt = attempts[key(feedback)]
        earliest = integer(attempt, "logical") + args.feedback_gap
        occasion = earliest
        while occasion % len(offsets) % args.feedback_period:
            occasion += 1
        require(physical(occasion) == integer(feedback, "physical"), f"{key(feedback)} has wrong PSFCH slot")

    monitored = defaultdict(list)
    missed = defaultdict(list)
    for occurrence, _ in events["unmonitored"]:
        missed[occurrence["station"]].append(integer(occurrence, "physical"))
    for received, _ in events["receive"]:
        if integer(received, "control") and integer(received, "attempt") == 0:
            monitored[received["rx"]].append(received)

    for result, resources in events["filter"]:
        horizon = range(integer(result, "windowStart"), integer(result, "windowEnd") + 1)
        initial = tuple(
            Resource(slot, subchannel)
            for slot in horizon
            if slot % cycle_slots in offset_indices
            for subchannel in range(integer(pool, "subchannels"))
        )
        sensing = range(integer(result, "senseStart"), integer(result, "senseEnd"))
        own_misses = {
            physical(logical(slot) + period)
            for period in set(periods.values())
            for slot in missed[result["tx"]]
            if slot in sensing and not integer(result, "reevaluation")
        }
        overlap = []
        for observed in monitored[result["tx"]]:
            seen_slot = integer(observed, "physical")
            if seen_slot not in sensing:
                continue
            for repeat in range(integer(result, "repetitions")):
                first_slot = logical(seen_slot) + periods[observed["tx"]] - repeat * periods[result["tx"]]
                if first_slot >= 0:
                    overlap.append(
                        SensedReservation(
                            Resource(physical(first_slot), integer(observed, "subchannel")),
                            args.priorities[observed["tx"]],
                            float(observed["rsrpDbm"]),
                        )
                    )
        powers = args.rsrp_thresholds[(args.priorities[result["tx"]] - 1) * 8 : args.priorities[result["tx"]] * 8]
        expected = filter_candidates(
            initial,
            tuple(overlap),
            dict(enumerate(powers, start=1)),
            args.retained_percent,
            frozenset(candidate for candidate in initial if candidate.slot in own_misses),
        )
        increases = {step.threshold_increase_db: step.candidates for step in expected}
        increase = integer(result, "thresholdIncreaseDb")
        require(increase in increases, f"unexpected threshold pass at slot {result['now']}")
        expected_resources = [(c.slot, c.first_subchannel) for c in increases[increase]]
        require(resources == expected_resources, f"candidate mismatch at slot {result['now']}, {result['tx']}")
    return attempts


def verify_links(events, attempts, args):
    receive = {(*key(event), event["rx"]): event for event, _ in events["receive"]}
    feedback = {key(event): event for event, _ in events["feedback"]}
    busy = {(integer(event, "physical"), event["station"]) for event, _ in events["unmonitored"]}
    delivered = Counter((event["tree"], event["rx"]) for event, _ in events["delivered"])
    expected_delivery = Counter()
    combined = defaultdict(float)
    expected_feedback = {}
    by_resource = defaultdict(list)
    for attempt in attempts.values():
        by_resource[attempt["physical"], attempt["subchannel"]].append(attempt)

    def milliwatts(dbm):
        return 10 ** (dbm / 10)

    def rx_dbm(tx, rx, distance):
        wavelength = 299_792_458 / args.frequency_hz
        attenuation = 20 * log10(4 * pi * max(1.0, distance) / wavelength)
        if {tx, rx} == {"source", "competitor"}:
            attenuation += args.hidden_loss_db
        return args.tx_dbm - attenuation

    noise = milliwatts(args.noise_dbm)
    for index, attempt in attempts.items():
        collocated = by_resource[attempt["physical"], attempt["subchannel"]]
        require(integer(attempt, "competing") == len(collocated) - 1, f"{index} co-channel count differs")
        sender = attempt["tx"]
        target = "source" if sender == "destination" else "destination"
        for receiver in STATIONS:
            if sender == receiver:
                continue
            event = receive[(*index, receiver)]
            received_dbm = rx_dbm(sender, receiver, float(event["distanceM"]))
            interference = sum(
                milliwatts(
                    rx_dbm(other["tx"], receiver, float(receive[(*key(other), receiver)]["distanceM"]))
                )
                for other in collocated
                if other != attempt and other["tx"] != receiver
            )
            sinr = milliwatts(received_dbm) / (noise + interference)
            sinr_db = 10 * log10(sinr)
            rsrp_dbm = received_dbm - 10 * log10(12 * 10)
            require(isclose(sinr_db, float(event["sinrDb"]), abs_tol=0.002), f"{index}/{receiver} SINR differs")
            require(
                isclose(rsrp_dbm, float(event["rsrpDbm"]), abs_tol=0.002), f"{index}/{receiver} RSRP differs"
            )
            deaf = (integer(attempt, "physical"), receiver) in busy
            first_stage = not deaf and sinr_db >= args.control_threshold_db
            second_stage = first_stage and sinr_db >= args.second_stage_threshold_db
            addressed = not feedback or receiver == target
            if feedback and addressed and second_stage:
                combined[attempt["tree"]] += sinr
            payload_sinr = combined[attempt["tree"]] if feedback and addressed else sinr
            data = second_stage and addressed and payload_sinr >= milliwatts(args.data_threshold_db)
            require(
                (deaf, first_stage, second_stage, data)
                == tuple(integer(event, field) for field in ("halfDuplex", "control", "secondStage", "data")),
                f"{index}/{receiver} decode states differ",
            )
            if feedback and addressed:
                expected_feedback[index] = -1 if not second_stage else int(
                    data or expected_delivery[attempt["tree"], receiver] > 0
                )
            if data and (not feedback or not expected_delivery[attempt["tree"], receiver]):
                expected_delivery[attempt["tree"], receiver] += 1

    require(delivered == expected_delivery, "application deliveries differ from reference decode")
    for index, event in feedback.items():
        data_tx = {attempt["tx"] for attempt in attempts.values() if attempt["physical"] == event["physical"]}
        sent = -1 if event["tx"] in data_tx else expected_feedback[index]
        require(sent == integer(event, "sent"), f"{index} transmitted HARQ response differs")
        cochannel = [
            other
            for other_index, other in feedback.items()
            if other_index != index
            and other["physical"] == event["physical"]
            and other["tx"] != event["rx"]
            and attempts[index]["subchannel"] == attempts[other_index]["subchannel"]
            and integer(other, "sent") != -1
        ]
        distances = {
            frozenset((other["tx"], other["rx"])): float(other["distanceM"])
            for other in feedback.values()
            if other["physical"] == event["physical"]
        }
        links = [frozenset((other["tx"], event["rx"])) for other in cochannel]
        if all(link in distances for link in links):
            desired = milliwatts(rx_dbm(event["tx"], event["rx"], float(event["distanceM"])))
            interference = sum(
                milliwatts(rx_dbm(other["tx"], event["rx"], distances[link]))
                for other, link in zip(cochannel, links)
            )
            sinr_db = 10 * log10(desired / (noise + interference))
            require(isclose(sinr_db, float(event["sinrDb"]), abs_tol=0.002), f"{index} PSFCH SINR differs")
            deaf = (integer(event, "physical"), event["rx"]) in busy
            received = -1 if deaf or sinr_db < args.feedback_threshold_db else sent
            require(integer(event, "received") == received, f"{index} received HARQ response differs")
        if (index[0], index[1] + 1) in attempts:
            require(integer(event, "received") != 1, f"{index} was retransmitted after an ACK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--bitmap", default="11101")
    parser.add_argument("--unavailable-slots", nargs="*", type=int, default=[])
    parser.add_argument("--numerology", type=int, choices=(0, 1, 2), default=0)
    parser.add_argument("--competitor-reservation-ms", type=int)
    parser.add_argument("--reservation-ms", type=int, default=100)
    parser.add_argument("--retained-percent", choices=(20, 35, 50), type=int, default=20)
    thresholds = parser.add_mutually_exclusive_group()
    thresholds.add_argument("--rsrp-threshold-db", type=float, default=-90)
    thresholds.add_argument("--rsrp-thresholds", nargs=64, type=float)
    parser.add_argument(
        "--priorities",
        nargs=3,
        type=int,
        default=(3, 3, 3),
        metavar=("SOURCE", "COMPETITOR", "DESTINATION"),
    )
    parser.add_argument("--frequency-hz", type=float, default=5.9e9)
    parser.add_argument("--tx-dbm", type=float, default=20)
    parser.add_argument("--noise-dbm", type=float, default=-105)
    parser.add_argument("--hidden-loss-db", type=float, default=0)
    parser.add_argument("--control-threshold-db", type=float, default=-4)
    parser.add_argument("--second-stage-threshold-db", type=float, default=-4)
    parser.add_argument("--data-threshold-db", type=float, default=2)
    parser.add_argument("--feedback-period", type=int, default=2)
    parser.add_argument("--feedback-gap", type=int, default=2)
    parser.add_argument("--feedback-threshold-db", type=float, default=-4)
    args = parser.parse_args()
    args.priorities = dict(zip(STATIONS, args.priorities))
    if args.rsrp_thresholds is None:
        args.rsrp_thresholds = [args.rsrp_threshold_db] * 64

    events = collect(args.log)
    if len(events["pool"]) != 1 or not events["attempt"]:
        parser.error("supply one detailed Mode 2 simulation log with at least one transmission")
    offsets = pool_grid(args.bitmap, set(args.unavailable_slots), args.numerology)
    attempts = verify_pool(events, args, offsets)
    verify_links(events, attempts, args)
    print(
        f"Matched {len(attempts)} transmissions, {len(events['filter'])} filter passes, "
        f"{len(events['receive'])} receiver outcomes, {len(events['feedback'])} feedback occasions "
        f"and {len(events['delivered'])} deliveries"
    )


if __name__ == "__main__":
    main()
