# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise the fleet pilot selector with a Git checkout and a stand-in launcher."""

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


FLEET = "integrations/simu5g/examples/fleet"
CELL = "integrations/simu5g/src/rodas/cellular"
PC5 = CELL + "/FleetRadio.cc"
TRAFFIC = CELL + "/FleetTraffic.ned"
G5 = "src/rodas/linklayer/ieee80211/ItsG5Interface.cc"


class FleetSelection(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.write(".gitignore", "__pycache__/\n")
        self.runner = self.root / FLEET / "run-changed"
        self.runner.parent.mkdir(parents=True)
        shutil.copy(Path(__file__).resolve().parents[2] / FLEET / "run-changed", self.runner)
        self.write(FLEET + "/campaign.py", """import json, sys
PATHS = ("G5", "Uu", "MEC", "PC5")
ROADS = ("highway", "urban", "rural", "tunnel")
SIZES = (10, 50, 100, 250, 500)
if __name__ == "__main__":
    print(json.dumps(sys.argv[1:]))
    sys.exit(7)
""")
        for path in (PC5, TRAFFIC, FLEET + "/fleet.xml", FLEET + "/cellular.ini"):
            self.write(path)
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-qm", "base")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Runner", "-c", "user.email=runner@example.org",
                        *args], cwd=self.root, check=True)

    def write(self, name, text="new"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def invoke(self, *args):
        return subprocess.run([self.runner, *args], cwd=self.runner.parent, text=True, capture_output=True)

    def selected(self, *args):
        result = self.invoke("--list", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.splitlines()

    def test_working_changes_and_base(self):
        self.write("README.md")
        self.assertEqual(self.selected(), [])
        self.write(PC5, "staged")
        self.git("add", PC5)
        self.assertEqual(self.selected(), ["highway-10-1 PC5"])
        self.write(G5)
        self.assertEqual(self.selected(), ["highway-10-1 G5", "highway-10-1 PC5"])
        self.git("commit", "-qm", "radio")
        self.assertEqual(self.selected(), ["highway-10-1 G5"])
        self.assertEqual(self.selected("--base", "HEAD^", "--files", PC5), ["highway-10-1 PC5"])
        missing = self.invoke("--list", "--base", "missing")
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("Cannot determine fleet changes", missing.stderr)

    def test_shared_and_unknown_changes(self):
        self.write(TRAFFIC, "unstaged")
        common = ["highway-10-1 G5", "highway-10-1 Uu", "highway-10-1 MEC"]
        self.assertEqual(self.selected(), common)
        self.write(FLEET + "/new input.ini")
        self.assertEqual(self.selected(), common + ["highway-10-1 PC5"])

    def test_cellular_maps(self):
        self.write(FLEET + "/cellular.ini", "unstaged")
        small = ["highway-10-1 Uu", "highway-10-1 MEC"]
        large = ["highway-500-1 Uu", "highway-500-1 MEC"]
        self.assertEqual(self.selected(), small)
        self.write(FLEET + "/fleet.xml", "changed")
        self.assertEqual(self.selected(), large)
        wrong_size = self.invoke("--list", "--sizes", "250")
        self.assertNotEqual(wrong_size.returncode, 0)
        self.assertIn("fleet.xml", wrong_size.stderr)
        self.write("integrations/simu5g/examples/radio/ipv4.xml")
        self.assertEqual(self.selected(), large + small)
        wrong_size = self.invoke("--list", "--sizes", "500")
        self.assertNotEqual(wrong_size.returncode, 0)
        self.assertIn("radio/ipv4.xml", wrong_size.stderr)

    def test_pilot_arguments_and_failure(self):
        self.write(PC5, "unstaged")
        result = self.invoke("--roads", "urban", "--sizes", "500", "--seeds", "2", "3", "--isolate")
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual(json.loads(result.stdout),
                         ["--paths", "PC5", "--sizes", "500", "--roads", "urban",
                          "--seeds", "2", "3", "--progress", "60", "--isolate"])
