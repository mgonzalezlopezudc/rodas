# SPDX-License-Identifier: LGPL-3.0-or-later
"""Replay checks for Mode 2 sensing and feedback without a Simu5G build."""

from collections import defaultdict
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "integrations/simu5g/sidelink"))
import replay


class SensingTest(unittest.TestCase):
    def setUp(self):
        self.args = SimpleNamespace(numerology=0, reservation_ms=100, competitor_reservation_ms=None,
                                    priorities={"source": 3, "competitor": 3}, rsrp_thresholds=[-90] * 64,
                                    retained_percent=20)
        self.events = defaultdict(list)
        self.events["pool"] = [(dict(cycleSlots=10240, logicalSlots=10240, reservationSlots=100, subchannels=2), [])]
        # All slots are usable. Each observation projects forward exactly 100 slots.
        for slot, power in [(7, -85), (3, -84), (6, -83), (2, -82), (4, -81), (3, -80), (8, -79)]:
            report = dict(rx="source", tx="competitor", physical=slot, subchannel=0,
                          control=1, attempt=0, rsrpDbm=power)
            self.events["receive"].append((report, []))
        # This receiver never performs a selection. Its slot is deliberately absent.
        self.events["receive"].append((dict(rx="destination", control=1, attempt=0), []))
        self.events["unmonitored"] = [(dict(station="source", physical=t), []) for t in (7, 5)]
        common = dict(tx="source", windowStart=102, windowEnd=107, repetitions=1)
        self.events["filter"] = [
            (dict(common, now=8, senseStart=2, senseEnd=7, reevaluation=0, thresholdIncreaseDb=0),
             [(102, 1), (103, 1), (104, 1), (106, 1), (107, 0), (107, 1)]),
            (dict(common, now=9, senseStart=5, senseEnd=8, reevaluation=1, thresholdIncreaseDb=0),
             [(102, 0), (102, 1), (103, 0), (103, 1), (104, 0), (104, 1), (105, 0), (105, 1), (106, 1), (107, 1)]),
        ]

    def test_overlapping_windows(self):
        with patch.object(replay, "filter_candidates", wraps=replay.filter_candidates) as select:
            replay.verify_pool(self.events, self.args, range(10240))
        # Inspect the filter inputs too. Two reports at one slot can exclude the same resource.
        reservations = [[(r.resource.slot, r.rsrp_dbm) for r in call.args[1]] for call in select.call_args_list]
        self.assertEqual(reservations, [
            [(103, -84), (106, -83), (102, -82), (104, -81), (103, -80)],
            [(107, -85), (106, -83)],
        ])

    def test_later_repetition_excludes_first_slot(self):
        # The competitor reserves slot 203. Our second transmission there
        # would start from slot 103, exactly at the lower selection bound.
        self.args.competitor_reservation_ms = 200
        self.events["receive"] = [(dict(rx="source", tx="competitor", physical=3, subchannel=0,
                                        control=1, attempt=0, rsrpDbm=-89), [])]
        fields = dict(tx="source", now=8, windowStart=103, windowEnd=104, repetitions=3,
                      senseStart=2, senseEnd=7, reevaluation=1, thresholdIncreaseDb=0)
        self.events["filter"] = [(fields, [(103, 1), (104, 0), (104, 1)])]
        replay.verify_pool(self.events, self.args, range(10240))
        fields["repetitions"] = 1
        with self.assertRaisesRegex(ValueError, "candidate mismatch at slot 8, source"):
            replay.verify_pool(self.events, self.args, range(10240))
        self.events["filter"][0][1].insert(0, (103, 0))
        replay.verify_pool(self.events, self.args, range(10240))

    def test_off_window_power_is_validated(self):
        # All three projections (103, 3 and a negative slot) miss the grid.
        self.events["receive"] = [(dict(rx="source", tx="competitor", physical=3, subchannel=0,
                                        control=1, attempt=0, rsrpDbm="nan"), [])]
        fields = dict(tx="source", now=8, windowStart=104, windowEnd=104, repetitions=3,
                      senseStart=2, senseEnd=7, reevaluation=1, thresholdIncreaseDb=0)
        self.events["filter"] = [(fields, [(104, 0), (104, 1)])]
        with self.assertRaisesRegex(ValueError, "finite powers"):
            replay.verify_pool(self.events, self.args, range(10240))

    def test_reject_excluded_resource(self):
        self.events["filter"][0][1].insert(0, (102, 0))
        with self.assertRaisesRegex(ValueError, "candidate mismatch at slot 8, source"):
            replay.verify_pool(self.events, self.args, range(10240))


class FeedbackTest(unittest.TestCase):
    def test_same_slot_interference(self):
        # Exercise only link accounting. The feedback schedule is supplied to the verifier.
        args = SimpleNamespace(frequency_hz=5.9e9, tx_dbm=20, noise_dbm=-105, hidden_loss_db=0,
                               control_threshold_db=-4, second_stage_threshold_db=-4,
                               data_threshold_db=100, feedback_threshold_db=-4)
        events = defaultdict(list)
        attempts = {}
        for tree, sender in enumerate(("source", "competitor")):
            key = dict(tree=tree, attempt=0)
            attempts[tree, 0] = dict(key, tx=sender, physical=20 + tree, subchannel=0, competing=0)
            for receiver in ("source", "competitor", "destination"):
                if receiver != sender:
                    # The 100 m free-space links have 37.1352 dB SNR. Only control decodes.
                    event = dict(key, rx=receiver, distanceM=100, sinrDb=37.1352, rsrpDbm=-88.6566,
                                 halfDuplex=0, control=1, secondStage=1, data=0)
                    events["receive"].append((event, []))
            reply = dict(key, tx="destination", rx=sender, distanceM=100, physical=24,
                         sent=0, received=0, sinrDb=-0.00084)
            events["feedback"].append((reply, []))

        # Equal-power simultaneous replies give close to 0 dB. Moving one restores both links.
        replay.verify_links(events, attempts, args)
        for reply, _ in events["feedback"]:
            reply["sinrDb"] = 37.1352
        with self.assertRaisesRegex(ValueError, "PSFCH SINR differs"):
            replay.verify_links(events, attempts, args)
        attempts[1, 0]["subchannel"] = 1
        replay.verify_links(events, attempts, args)
        attempts[1, 0]["subchannel"] = 0
        events["feedback"][1][0]["physical"] = 26
        replay.verify_links(events, attempts, args)
