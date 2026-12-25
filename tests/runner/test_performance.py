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

    def test_sustained_slowdown_requires_distinct_matching_commits(self):
        self.prior["commit"] = "previous"
        self.prior["history"] = [dict(deepcopy(self.current), commit=str(i)) for i in range(3)]
        self.current["replay"]["elapsed_seconds"] = 2.4
        self.assertNotIn("Sustained", self.report())
        self.prior["replay"]["elapsed_seconds"] = 2.5
        self.assertIn("Sustained slowdown in connected replay", self.report())
        oldest = self.prior["history"][-1]
        oldest["replay"]["output_sha256"] = "different results"
        self.assertNotIn("Sustained", self.report())
        oldest["replay"]["output_sha256"] = "output"
        oldest["commit"] = self.current["commit"]
        self.assertNotIn("Sustained", self.report())

    def test_history_is_bounded_flat_and_newest_first(self):
        history = runpy.run_path(str(SCRIPT))["previous_commits"]
        prior = dict(commit="a", history=[dict(commit=str(i)) for i in range(20)])
        self.assertEqual(history(self.current, prior), [dict(commit="a"), *prior["history"][:11]])
        self.assertEqual(history(self.current, {}), [])

    def test_sustained_slowdown_matches_each_mode_independently(self):
        for sample in (self.current, self.prior):
            sample["release"] = deepcopy(sample["release"])
            sample["release"]["native"] = dict(sample["release"]["native"], elapsed_seconds=3)
        self.prior["commit"] = "previous"
        self.prior["history"] = [dict(deepcopy(self.current), commit=str(i)) for i in range(3)]
        for sample in self.prior["history"]:
            sample["release"]["native"]["elapsed_seconds"] = 2
            sample["debug"]["workload"] = "other"
        self.assertIn("Sustained slowdown in release native", self.report())
        self.prior["history"][0]["release"]["workload"] = "different"
        self.assertNotIn("Sustained", self.report())

    def test_setup_alert_requires_matching_cache_states(self):
        self.current["debug"]["setup"] = dict(elapsed_seconds=24, packages="hit", compiler="exact")
        self.prior = dict(deepcopy(self.current), commit="previous")
        self.prior["history"] = [dict(deepcopy(self.current), commit=str(i)) for i in range(3)]
        for sample in self.prior["history"]:
            sample["debug"]["setup"]["elapsed_seconds"] = 20
        alert = "Sustained slowdown in debug setup"
        self.assertIn(alert, self.report())
        oldest = self.prior["history"][-1]["debug"]
        setup = oldest.pop("setup")
        self.assertNotIn(alert, self.report())
        for change in (dict(packages="miss"), dict(packages="fallback"), dict(compiler="fallback"),
                       dict(compiler="miss")):
            with self.subTest(change=change):
                oldest["setup"] = dict(setup, **change)
                self.assertNotIn(alert, self.report())
        oldest["setup"] = setup
        oldest["workload"] = "other"
        self.assertNotIn(alert, self.report())
        self.current["debug"]["setup"]["packages"] = "fallback"
        self.assertIn("debug | 24 | fallback | exact", self.report())

    def test_phase_fingerprints(self):
        fingerprint = runpy.run_path(str(SCRIPT))["fingerprint"]

        def changed(path):
            entry = b"100644 abc 0\t" + path.encode()
            return {phase for phase in ("build", "smoke", "native")
                    if fingerprint(phase, [], ["cmd"], "") != fingerprint(phase, [entry], ["cmd"], "")}

        self.assertEqual(changed("tests/native-trials.csv"), set())
        self.assertEqual(changed("tests/README.md"), set())
        self.assertEqual(changed("src/model.cc"), {"build"})
        self.assertEqual(changed("tests/smoke"), {"smoke"})
        self.assertEqual(changed("tests/protocol/fault.test"), {"native"})
        self.assertEqual(changed("tests/parallel-fixtures.py"), {"native"})
        self.assertEqual(changed("tests/run-extended"), {"native"})
        self.assertEqual(changed("examples/config.ini"), {"smoke", "native"})
        baseline = fingerprint("native", [], ["cmd", "4"], "")
        self.assertNotEqual(baseline, fingerprint("native", [], ["cmd", "2"], ""))
        self.assertNotEqual(baseline, fingerprint("native", [], ["cmd", "4"], "inet.examples"))

    def test_phase_mismatch_suppresses_only_affected_rows_and_trends(self):
        self.prior["commit"] = "previous"
        self.prior["history"] = [dict(deepcopy(self.prior), commit=str(i)) for i in range(3)]
        self.current["debug"]["native"].update(inputs="new", elapsed_seconds=4)
        self.prior["debug"]["native"].update(inputs="old", elapsed_seconds=4)
        report = self.report()
        self.assertNotIn("Sustained", report)
        self.assertIn("| debug native | 4.000 | — |", report)
        self.assertIn("| debug build | 2.000 | +0.0% |", report)
        self.assertIn("| debug smoke | 2.000 | +0.0% |", report)
        self.assertIn("| release native | 2.000 | +0.0% |", report)
        self.assertIn("| debug | hit | 3/4 (75.0%) | — |", report)

    def test_native_cache_log_counts_final_results(self):
        simulation = runpy.run_path(str(SCRIPT))["simulation"]
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            for phase in ("build", "native", "smoke"):
                (folder / f"{phase}.json").write_text("{}")
            for name in ("framework", "workload", "cpu"):
                (folder / f"{name}.txt").write_text("sample")
            (folder / "ccache.txt").write_text("direct_cache_hit 8\npreprocessed_cache_hit 1\ncache_miss 1\n")
            self.assertNotIn("compiler", simulation(folder)["native"])
            (folder / "native-compiler.log").write_text(
                "# file.cc\ndirect_cache_miss\npreprocessed_cache_hit\n"
                "# probe.cc\ndirect_cache_hit\n# other.cc\ndirect_cache_miss\ncache_miss\n")
            result = simulation(folder)
            self.assertEqual(result["native"]["compiler"], dict(hits=2, calls=3))
            self.assertEqual(result["compiler"], dict(hits=9, calls=10))

    def test_native_warm_alert_requires_comparable_runs_and_material_delay(self):
        current = self.current["debug"]["native"]
        prior = self.prior["debug"]["native"]
        current.update(elapsed_seconds=30, compiler=dict(hits=95, calls=100))
        prior.update(elapsed_seconds=25)
        self.assertNotIn("Warm native", self.report())
        prior["compiler"] = dict(hits=95, calls=100)
        self.assertIn("Warm native slowdown in debug", self.report())
        current["elapsed_seconds"] = 29.99
        self.assertNotIn("Warm native", self.report())
        current["elapsed_seconds"], prior["elapsed_seconds"] = 6, 2
        self.assertNotIn("Warm native", self.report())
        current["elapsed_seconds"] = 10
        prior["compiler"]["hits"] = 94
        self.assertNotIn("Warm native", self.report())
        prior["compiler"]["hits"] = 100
        prior["inputs"] = "other"
        self.assertNotIn("Warm native", self.report())
        current["compiler"]["hits"] = 90
        self.assertIn("Review `native-compiler.log`", self.report())
        current["compiler"] = dict(hits=0, calls=0)
        self.assertNotIn("Review `native-compiler.log`", self.report())

    def test_probe_groups_use_worker_time_and_final_cache_outcomes(self):
        lines = [
            "# support.cc", "cache_miss", "# build\tshared\t0\t1",
            "# can.cc", "direct_cache_miss", "preprocessed_cache_hit",
            "# build\tprotocol/can/a.test\t1\t4",
            "# flex.cc", "cache_miss", "# build\tprotocol/flexray/a.test\t2\t6",
            "# can.cc", "direct_cache_hit", "# extra.cc", "cache_miss",
            "# build\tprotocol/can/a.test\t2\t5",
            "# build\tunit/b.test\t7\t7.5",
        ]
        groups = runpy.run_path(str(SCRIPT))["probe_groups"]
        self.assertEqual(groups(lines), {
            "shared": dict(builds=1, seconds=1, hits=0, misses=1),
            "can": dict(builds=2, seconds=6, hits=2, misses=1),
            "flexray": dict(builds=1, seconds=4, hits=0, misses=1),
            "unit": dict(builds=1, seconds=0.5, hits=0, misses=0),
        })
        self.assertEqual(groups(["# old.cc", "cache_miss"]), {})
