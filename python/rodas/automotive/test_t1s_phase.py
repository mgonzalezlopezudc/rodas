# SPDX-License-Identifier: LGPL-3.0-or-later
"""Probe the exploratory receiver with externally timed voltage samples."""
import unittest

from rodas.automotive.t1s import recover


class ReceiverPhase(unittest.TestCase):
    def test_selected_samples(self):
        for step in (1, 2):
            for phase in (-20 + step, -step, 0, step, 20 - step):
                with self.subTest(step=step, phase=phase):
                    samples = [0.] * (170 // step)
                    # Ten ns of silence before the first half-bit. The two
                    # centres in each bit are 40 ns apart. Only one grid
                    # point per half-bit is above the receiver threshold.
                    for centre, voltage in zip((30, 70, 110, 150), (1., 1., -1., 1.)):
                        samples[(centre + phase) // step] = voltage
                    self.assertEqual(recover(samples, step, 10, 2, phase_ns=phase), (0, 1))
                    if phase:
                        with self.assertRaisesRegex(ValueError, "Indeterminate level at bit 0"):
                            recover(samples, step, 10, 2)

    def test_invalid_phase(self):
        for phase in (-22, -20, -1, 0.5, 1, 20, 22):
            with self.subTest(phase=phase), self.assertRaisesRegex(ValueError, "Invalid receiver timing"):
                recover([1.] * 40, 2, 0, 1, phase_ns=phase)
