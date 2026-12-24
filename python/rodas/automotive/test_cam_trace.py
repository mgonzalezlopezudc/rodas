# SPDX-License-Identifier: LGPL-3.0-or-later

import unittest

from rodas.automotive.cam_trace import held_fixes


# The ramp vehicle's first fix after wrap used by a CAM in HeldPosition.
# (64000 + 1665) mod 65536 = 129. Generation would instead give 149.
TRACE = """1.665|ramp.position|Position fix latitudeE7=566 longitudeE7=3779
1.685794561985|ramp.cam|Generated CAM treeId=156 stationId=11 generationDeltaTime=129 ms
1.686010635831|main.cam|CAM payload treeId=156 hex=02020000000b00814056b49d66cd693c187ffffffc2230d41e00319fc2ee7e3fe1ed0737feebfff6000000
"""


class HeldFixTest(unittest.TestCase):
    def test_wrapped_fix(self):
        self.assertEqual(held_fixes(TRACE, "ramp", "main", 64000), {1.685794561985: 1665})

    def test_generation_time_substitution(self):
        restamped = TRACE.replace("=129 ms", "=149 ms").replace("000b0081", "000b0095")
        with self.assertRaisesRegex(ValueError, "disagrees with position fix"):
            held_fixes(restamped, "ramp", "main", 64000)

    def test_wrong_position(self):
        with self.assertRaisesRegex(ValueError, "disagrees with position fix"):
            held_fixes(TRACE.replace("3779", "3780"), "ramp", "main", 64000)

    def test_unmatched_reception(self):
        with self.assertRaisesRegex(ValueError, "Unexpected CAM tree"):
            held_fixes(TRACE.replace("156 hex", "157 hex"), "ramp", "main", 64000)
