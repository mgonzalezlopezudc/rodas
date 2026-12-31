# SPDX-License-Identifier: LGPL-3.0-or-later
"""Replay the NR sidelink Mode 2 candidate filter with precomputed overlaps."""

import argparse
from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Resource:
    slot: int
    first_subchannel: int
    subchannels: int = 1

    def __post_init__(self) -> None:
        if self.first_subchannel < 0 or self.subchannels < 1:
            raise ValueError("A resource needs a nonnegative start and positive width")

    def overlaps(self, other: "Resource") -> bool:
        return (
            self.slot == other.slot
            and self.first_subchannel < other.first_subchannel + other.subchannels
            and other.first_subchannel < self.first_subchannel + self.subchannels
        )


@dataclass(frozen=True)
class SensedReservation:
    resource: Resource
    rx_priority: int
    rsrp_dbm: float


@dataclass(frozen=True)
class FilterPass:
    threshold_increase_db: int
    candidates: tuple[Resource, ...]


def filter_candidates(
    candidates: tuple[Resource, ...],
    reservations: tuple[SensedReservation, ...],
    thresholds_dbm: Mapping[int, int],
    retained_percent: int,
    unmonitored_candidates: frozenset[Resource] = frozenset(),
) -> tuple[FilterPass, ...]:
    """Evaluate TS 38.214 V16.11.0 §8.1.4 steps 4–7 for one initial slot.

    The caller supplies the initial candidate grid, projected SCI reservations,
    precomputed exclusions for unmonitored slots, and finite thresholds by
    received priority for one transmit priority. The final pass is the set
    reported to MAC.
    """
    if not candidates or len(candidates) != len(set(candidates)):
        raise ValueError("The initial candidate grid must be nonempty and unique")
    if retained_percent not in (20, 35, 50):
        raise ValueError("The retained percentage must be 20, 35 or 50")
    if not unmonitored_candidates.issubset(candidates):
        raise ValueError("Unmonitored-slot exclusions must belong to the initial grid")
    by_slot = {}
    for reservation in reservations:
        priority = reservation.rx_priority
        if not 1 <= priority <= 8 or priority not in thresholds_dbm:
            raise ValueError("Each reservation needs a threshold for its received priority (1–8)")
        if not isfinite(reservation.rsrp_dbm) or not isfinite(thresholds_dbm[priority]):
            raise ValueError("This calculation requires finite powers and thresholds")
        by_slot.setdefault(reservation.resource.slot, []).append(reservation)

    minimum_count = (retained_percent * len(candidates) + 99) // 100
    eligible = tuple(candidate for candidate in candidates if candidate not in unmonitored_candidates)
    if len(eligible) < minimum_count:
        # Step 5a restores the original grid before power-based exclusions.
        eligible = candidates

    passes = []
    increase_db = 0
    while True:
        remaining = tuple(
            candidate
            for candidate in eligible
            if not any(
                reservation.resource.overlaps(candidate)
                and reservation.rsrp_dbm > thresholds_dbm[reservation.rx_priority] + increase_db
                for reservation in by_slot.get(candidate.slot, ())
            )
        )
        passes.append(FilterPass(increase_db, remaining))
        if len(remaining) >= minimum_count:
            return tuple(passes)
        increase_db += 3


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retained-percent", choices=(20, 35, 50), type=int, default=50)
    args = parser.parse_args()

    candidates = tuple(Resource(slot, subchannel) for slot in range(101, 105) for subchannel in range(2))
    reservations = (
        SensedReservation(Resource(101, 0), 2, -74),
        SensedReservation(Resource(101, 1), 5, -86),
        SensedReservation(Resource(102, 0), 2, -87),
        SensedReservation(Resource(102, 1), 2, -80),
        SensedReservation(Resource(103, 0), 5, -77),
        SensedReservation(Resource(103, 1), 5, -82),
        SensedReservation(Resource(104, 0), 2, -83),
    )
    thresholds_dbm = {2: -90, 5: -88}
    print("Increase   Priority 2   Priority 5   Remaining (slot:subchannel)")
    for result in filter_candidates(candidates, reservations, thresholds_dbm, args.retained_percent):
        resources = " ".join(
            f"{candidate.slot}:{candidate.first_subchannel}" for candidate in result.candidates
        )
        print(
            f"{result.threshold_increase_db:>3} dB"
            f" {thresholds_dbm[2] + result.threshold_increase_db:>8} dBm"
            f" {thresholds_dbm[5] + result.threshold_increase_db:>8} dBm"
            f"   {len(result.candidates)}/{len(candidates)}  {resources}"
        )


if __name__ == "__main__":
    main()
