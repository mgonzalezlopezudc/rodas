# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check contact summaries on small, matched sets of braking episodes."""

from contextlib import redirect_stdout
import csv
from io import StringIO
from itertools import combinations, product
from pathlib import Path
from statistics import mean, quantiles
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import capability
import risk


class CapabilitySweepTest(unittest.TestCase):
    def setUp(self):
        self.data = {}
        self.groups = {policy: {} for policy in ("known", "point", "bounded")}
        # Contact outcomes are ordered by the fixed 15, 30 and 45 ms intervals.
        cases = [
            ("3.55", "0.19", (0, 1, 0), (15, 30, 15)),
            ("3.65", "0.20", (1, 1, 0), (45, 45, 15)),
            ("3.65", "0.19", (1, 1, 0), (30, 15, 15)),
            ("", "0.20", (0, 0, 1), (45, 45, 45)),
        ]
        self.episodes = range(2000, 2000 + len(cases))
        decisions = {15: "urgent", 30: "relaxed", 45: "relaxed"}
        for episode, (gap, cbr, contacts, live_intervals) in zip(self.episodes, cases):
            self.data[episode, "risk"] = dict(episode=str(episode), estimate_m=gap,
                                              effective_cbr=cbr, interval_ms=str(live_intervals[0]),
                                              speed="12", lead="8", rear="6")
            for interval, contact in zip((15, 30, 45), contacts):
                self.data[episode, f"fixed{interval}"] = dict(interval_ms=str(interval),
                                                             contact=str(contact), tx_us=str(1800 // interval))
            for policy, interval in zip(self.groups, live_intervals):
                decision = decisions[interval] if gap else "fallback"
                self.groups[policy][episode] = dict(interval_ms=interval, decision=decision)

    def test_sweep_matches_full_redraws(self):
        expected = []
        for error, policy in product((0, .1, .25, .5, 1), ("point", "bounded")):
            draws = []
            for draw in range(501):
                rows = []
                for episode in self.episodes:
                    interval, _ = capability.replay(self.data, episode, policy, error, draw)
                    rows.append(self.data[episode, f"fixed{interval}"])
                draws.append(rows)
            first = draws[0]
            totals = [sum(int(row["contact"]) for row in rows) for rows in draws]
            pct = quantiles(totals[1:], n=20, method="inclusive")
            expected.append(dict(error=error, policy=policy, n=len(first),
                                 fast=sum(row["interval_ms"] == "15" for row in first),
                                 contacts=totals[0], redraw_mean=mean(totals[1:]),
                                 redraw_p05=pct[0], redraw_p95=pct[-1],
                                 mean_tx_us=mean(float(row["tx_us"]) for row in first)))

        with patch.object(risk, "EPISODES", self.episodes):
            self.assertEqual(capability.sweep(self.data, self.groups), expected)

    def test_sweep_rejects_live_decision_mismatch(self):
        # The 15 and 30 ms runs for this episode have the same contact outcome.
        with patch.object(risk, "EPISODES", self.episodes):
            for interval, decision in [(30, "urgent"), (15, "relaxed"), (30, "relaxed")]:
                with self.subTest(interval=interval, decision=decision):
                    self.groups["point"][2002] = dict(interval_ms=interval, decision=decision)
                    with self.assertRaisesRegex(ValueError, "2002: replay disagrees with live point decision"):
                        capability.sweep(self.data, self.groups)


class RiskDiagnosisTest(unittest.TestCase):
    def test_diagnose_matches_enumeration_within_each_load(self):
        # Each tuple gives the busy ratio, observed interval, relaxed interval
        # (None for a fallback), and contact outcomes at 15, 30 and 45 ms.
        groups = [
            (20, [
                (.19, 15, 30, (0, 1, 1)),
                (.20, 45, 45, (0, 0, 1)),
                (.25, 45, 45, (1, 1, 0)),
                (.10, 30, 30, (1, 1, 0)),
                (.30, 45, 45, (0, 1, 0)),
                (.30, 45, None, (0, 0, 1)),
            ]),
            (4, [
                (.19, 15, 30, (1, 0, 1)),
                (.30, 15, 45, (0, 1, 1)),
                (.30, 45, 45, (0, 1, 0)),
                (.19, 30, 30, (1, 0, 1)),
                (.19, 15, None, (0, 1, 1)),
            ]),
        ]
        rows = []
        observed = 0
        fallback = 0
        totals_by_load = []
        episode = 2000
        for load, cases in groups:
            usable = []
            urgent = 0
            for cbr, selected, relaxed, contacts in cases:
                contact_by_interval = dict(zip((15, 30, 45), contacts))
                contact = contact_by_interval[selected]
                observed += contact
                if relaxed is None:
                    decision = "fallback"
                    fallback += contact
                else:
                    decision = "urgent" if selected == 15 else "relaxed"
                    urgent += selected == 15
                    usable.append((contact_by_interval[15], contact_by_interval[relaxed]))
                rows.append(dict(episode=episode, policy="risk", load_ms=load, effective_cbr=cbr,
                                 decision=decision, contact=contact, gap=4, speed=12,
                                 reference_ms=60, estimate_m="" if relaxed is None else 4))
                for interval, outcome in contact_by_interval.items():
                    rows.append(dict(episode=episode, policy=f"fixed{interval}", contact=outcome))
                episode += 1
            totals_by_load.append([
                sum(fast if index in selected else slow for index, (fast, slow) in enumerate(usable))
                for selected in combinations(range(len(usable)), urgent)
            ])
        totals = [fallback + sum(counts) for counts in product(*totals_by_load)]

        output = StringIO()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "risk.csv"
            with path.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)
            with redirect_stdout(output):
                risk.diagnose(path)

        lines = output.getvalue().splitlines()
        self.assertIn(f"Mean contacts under reassignment {mean(totals)}", lines)
        fraction = sum(total <= observed for total in totals) / len(totals)
        self.assertIn(f"Fraction at or below observed {fraction}", lines)
