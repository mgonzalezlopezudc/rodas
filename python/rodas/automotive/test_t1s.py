# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check transition times and known lossless junction responses."""
import math
import unittest

from rodas.automotive.t1s import Segment, data_bits, encode, recover


class T1sWaveform(unittest.TestCase):
    def test_data_transitions(self):
        # Draft 0.3 data groups 11110 and 01001 sent least significant bit first.
        bits = data_bits(b"\x10")
        self.assertEqual(bits, (0, 1, 1, 1, 1, 1, 0, 0, 1, 0))
        signal = encode(bits, 2)
        self.assertEqual(len(signal), 400)
        self.assertEqual(set(signal), {-1, 1})
        edges = [2*i for i in range(1, len(signal)) if signal[i] != signal[i-1]]
        self.assertEqual(edges, [80, 120, 160, 200, 240, 280, 320, 360, 400, 440, 480, 560, 640, 680, 720])
        for polarity in (1, -1):
            self.assertEqual(recover([polarity*v for v in signal], 2, 0, 10), bits)

    def test_step_response(self):
        # 100 ohm branches, matched source and far end. One-way delays
        # to junction, receiver and stub end are 20, 40 and 10 ns.
        for load, far_levels, first_tap in ((100, (2/3, 2/3, 2/3), 2/3),
                                           (math.inf, (2/3, 10/9, 26/27), 4/3),
                                           (0, (2/3, 2/9, 2/27), 0)):
            with self.subTest(load=load):
                junction, far, tap = Segment(load_ohm=load).propagate([1]*80, 1)
                self.assertEqual(junction[:20], [0]*20)
                self.assertAlmostEqual(junction[20], 2/3)
                self.assertEqual(tap[:30], [0]*30)
                self.assertAlmostEqual(tap[30], first_tap)
                self.assertEqual(far[:60], [0]*60)
                for t, level in zip((60, 80, 100), far_levels):
                    for i in range(t, t+20):
                        self.assertAlmostEqual(far[i], level)

    def test_resolution_and_fault(self):
        bits = data_bits(bytes(range(256)))
        segment = Segment(load_ohm=math.inf)
        coarse = segment.propagate(encode(bits, 2), 2)
        fine = segment.propagate(encode(bits, 1), 1)
        for a, b in zip(coarse, fine):
            self.assertEqual(a, b[::2])
        for step, samples in ((2, coarse), (1, fine)):
            self.assertEqual(recover(samples[1], step, 60, len(bits)), bits)
        _, shorted, _ = Segment(load_ohm=0).propagate(encode([0], 2), 2)
        with self.assertRaisesRegex(ValueError, "Indeterminate level at bit 0"):
            recover(shorted, 2, 60, 1)
        with self.assertRaisesRegex(ValueError, "Missing clock transition at bit 1"):
            recover([1]*80, 2, 0, 2)
        with self.assertRaisesRegex(ValueError, "Truncated waveform"):
            recover([1]*39, 2, 0, 1)
