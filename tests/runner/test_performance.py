"""Check which successful CI jobs can be compared."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "performance.py"


class PerformanceTest(unittest.TestCase):
    def setUp(self):
        timing = dict(elapsed_seconds=2, cpu_seconds=1, peak_rss_kib=1024)
        mode = dict(build=timing.copy(), smoke=timing.copy(), native=timing.copy(), workload="test",
                    framework="hit", compiler=dict(hits=3, calls=4))
        self.current = dict(commit="123", debug=mode, release=deepcopy(mode),
                            replay=dict(timing, input_sha256="input", output_sha256="output"))
        self.prior = deepcopy(self.current)

    def report(self):
        output = StringIO()
        with redirect_stdout(output):
            runpy.run_path(str(SCRIPT))["report"](self.current, self.prior)
        return output.getvalue()

    def test_compare_only_matching_results(self):
        self.prior["replay"]["elapsed_seconds"] = 1
        self.assertIn("+100.0%", self.report())
        self.prior["replay"]["output_sha256"] = "changed"
        with self.assertRaisesRegex(ValueError, "different output"):
            self.report()
        self.prior["replay"]["input_sha256"] = "new experiment"
        self.assertNotIn("+100.0%", self.report())
        self.prior["debug"]["workload"] = "other"
        self.prior["release"]["native"]["elapsed_seconds"] = 4
        report = self.report()
        for step in ("build", "smoke", "native"):
            self.assertIn(f"| debug {step} | 2.000 | — | 1.000 | 1.0 | — |", report)
        self.assertIn("| release native | 2.000 | -50.0% |", report)
        self.assertIn("| debug | hit | 3/4 (75.0%) | — |", report)
        self.assertIn("| release | hit | 3/4 (75.0%) | 3/4 (75.0%) |", report)

    def test_failed_command_cannot_publish_timings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "timing.json"
            measure = runpy.run_path(str(SCRIPT))["measure"]
            with self.assertRaises(subprocess.CalledProcessError):
                measure(path, [sys.executable, "-c", "raise SystemExit(7)"])
            self.assertFalse(path.exists())
