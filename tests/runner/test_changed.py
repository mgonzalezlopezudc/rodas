"""Check native fixture selection against real Git working trees."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class ChangedTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.runner = self.root / "tests/run-changed"
        self.runner.parent.mkdir()
        shutil.copy(Path(__file__).resolve().parents[1] / "run-changed", self.runner)
        self.files = ["tests/protocol/can/frame.test", "tests/protocol/lin/signal.test",
                      "tests/unit/CanBitTiming_1.test", "tests/unit/CanFrameVectors_1.test"]
        for path in self.files:
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text("fixture")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-qm", "base")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Runner", "-c", "user.email=runner@example.org",
                        *args], cwd=self.root, check=True)

    def invoke(self, *args):
        return subprocess.run([self.runner, *args], cwd=self.root / "tests", text=True, capture_output=True)

    def selected(self, *args):
        result = self.invoke("--list", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.splitlines()

    def test_working_tree_and_base(self):
        (self.root / "README.md").touch()
        self.assertEqual(self.selected(), [])
        (self.root / self.files[0]).write_text("staged")
        self.git("add", self.files[0])
        (self.root / self.files[1]).write_text("unstaged")
        new = "tests/unit/new case.test"
        (self.root / new).touch()
        self.assertEqual(self.selected(), [*self.files[:2], new])
        self.git("commit", "-qm", "one edit")
        self.assertEqual(self.selected(), [self.files[1], new])
        self.assertEqual(self.selected("--base", "HEAD^"), [*self.files[:2], new])
        self.assertNotEqual(self.invoke("--list", "--base", "missing").returncode, 0)

    def test_shared_inputs_and_removal(self):
        (self.root / "tests/protocol/can/CanTestChecks.h").touch()
        self.assertEqual(self.selected(), [self.files[0], *self.files[2:]])
        shared = self.root / "tests/run-test"
        shared.touch()
        self.assertEqual(self.selected(), self.files)
        shared.unlink()
        (self.root / self.files[0]).unlink()
        self.assertEqual(self.selected(), self.files[1:])

    def test_passes_arguments_and_failure(self):
        launcher = self.root / "tests/run-extended"
        launcher.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > arguments\nexit 7\n')
        launcher.chmod(0o755)
        self.git("add", "tests/run-extended")
        self.git("commit", "-qm", "launcher")
        new = "tests/unit/new case.test"
        (self.root / new).touch()
        self.assertEqual(self.invoke("--jobs", "2").returncode, 7)
        self.assertEqual((self.root / "arguments").read_text().splitlines(),
                         ["--reuse-probe-rules", "--jobs", "2", "--batch-generate", "--keep-going", new])
