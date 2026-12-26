"""Exercise the real native runner with small stand-ins for the OMNeT++ tools."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class NativeRunnerTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name)
        self.tool("opp_makemake", """cat > Makefile <<'EOF'
all:
\tmkdir -p "$(O)"
\techo "$(MODE)" > "$(O)/mode"
EOF
""")
        self.tool("opp_test", """
file=${!#}
if [[ $1 == gen ]]; then
    work=$3
    mkdir "$work/case"
    if [[ $file != plain.test ]]; then touch "$work/case/test.cc"; fi
    exit 0
fi
work=$4
if [[ -f "$file.output" ]]; then
    cp "$file.output" "$work/case/test.out"
fi
if [[ $file == range.test ]]; then
    [[ "$*" == *" -r 2..3 "* ]]
    for run in 2 3; do
        echo "Preparing for running configuration General, run #$run..."
        echo "PROTOCOLTEST sample: PASS"
    done > "$work/case/test.out"
fi
if [[ -d arrivals ]]; then
    # Neither copy may finish before both workers have entered the run phase.
    mkdir "arrivals/$work"
    for attempt in {1..100}; do
        arrived=(arrivals/.rodas-test.*)
        if (( ${#arrived[@]} == 2 )); then break; fi
        sleep 0.05
    done
    (( ${#arrived[@]} == 2 ))
fi
if [[ $file == plain.test ]]; then
    [[ ! -e "$work/Makefile" && "$*" != *" -l "* ]]
else
    [[ $(cat "$work/.build/mode") == "$RODAS_MODE" && "$*" == *" -l $PWD/$work/probe "* ]]
fi
echo "$file $work $RODAS_MODE"
if [[ $file == fail*.test ]]; then
    echo "diagnostic for $file" > "$work/case/test.err"
    exit 1
fi
""")

    def tool(self, name, script):
        path = self.directory / name
        path.write_text("#!/bin/bash\nset -eu\n" + script)
        path.chmod(0o755)

    def invoke(self, *args, mode=None):
        for arg in args:
            if arg.endswith(".test"):
                (self.directory / arg).touch()
        env = dict(os.environ, PATH=f"{self.directory}:{os.environ['PATH']}",
                   RODAS_ROOT=str(ROOT), INET_ROOT=str(self.directory))
        env.pop("MODE", None)
        if mode:
            env["MODE"] = mode
        return subprocess.run([ROOT / "tests/run-test", *args], cwd=self.directory, env=env,
                              text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)

    def test_extended_shares_support_and_cleans_up_on_failure(self):
        tests = self.directory / "tests"
        support = tests / "protocol/support"
        suite = tests / "protocol/flexray"
        support.mkdir(parents=True)
        suite.mkdir()
        (support / "RodasProtocolTester.cc").touch()
        (suite / "FlexRayTestSupport.cc").touch()
        for name in ("run-extended", "run-test", "parallel-fixtures.py"):
            shutil.copy(ROOT / "tests" / name, tests)
        owned = support / ".rodas-test.release"
        owned.mkdir()
        self.tool("opp_makemake", """if [[ -f RodasProtocolTester.cc ]]; then
    [[ -f FlexRayTestSupport.cc ]]
    echo "$PWD" >> "$RODAS_ROOT/builds"
else
    [[ ! -e FlexRayTestSupport.cc ]]
    if [[ -f case/pass.test ]]; then
        [[ " $* " == *" -DRODAS_FORWARD_DECLARE_FLEXRAY_CONTROLLER "* ]]
    else
        [[ " $* " != *" -DRODAS_FORWARD_DECLARE_FLEXRAY_CONTROLLER "* ]]
    fi
    touch flags-checked
fi
echo 'all: ; @true' > Makefile
""")
        self.tool("opp_test", """
if [[ $1 == gen ]]; then
    mkdir "$3/case"
    touch "$3/case/test.cc" "$3/case/${!#}"
    exit 0
fi
[[ -e "$4/flags-checked" ]]
[[ "$RODAS_MODE" == release && "$*" == *" -l $RODAS_SHARED_TESTER "* ]]
[[ "$*" == *" -l $PWD/$4/probe "* && ! -e "$4/RodasProtocolTester.cc" ]]
[[ -e "${RODAS_SHARED_TESTER%/*}/RodasProtocolTester.cc" ]]
echo "checked ${!#}"
if [[ ${!#} == fail.test ]]; then
    echo failed > "$4/case/test.err"
    exit 1
fi
""")
        env = dict(os.environ, PATH=f"{self.directory}:{os.environ['PATH']}",
                   RODAS_ROOT=str(self.directory), INET_ROOT=str(self.directory), MODE="release")
        include = '#include "FlexRayTestSupport.h"\n'
        (suite / "pass.test").write_text(include)
        (suite / "fail.test").write_text(include + "FlexRayController *controller;\n")
        result = subprocess.run([tests / "run-extended", "--jobs", "2", "--keep-going", "pass.test", "fail.test"],
                                cwd=suite, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("checked pass.test", result.stdout)
        self.assertIn("checked fail.test", result.stdout)
        self.assertEqual(len((self.directory / "builds").read_text().splitlines()), 1)
        self.assertEqual(list(support.glob(".rodas-test.*")), [owned])
        self.assertFalse(list(suite.glob(".rodas-test.*")))

    def test_serial_work_paths_and_modes(self):
        result = self.invoke("probe.test", "probe.test", "plain.test")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.count("probe.test ./.rodas-test.debug.probe debug"), 2)
        self.assertIn("plain.test ./.rodas-test.debug.plain debug", result.stdout)
        self.assertFalse(list(self.directory.glob(".rodas-test.*")))

    def test_parallel_duplicate_avoids_existing_directory(self):
        (self.directory / "arrivals").mkdir()
        owned = self.directory / ".rodas-test.release.probe"
        owned.mkdir()
        (owned / "keep").touch()
        result = self.invoke("--jobs", "2", "probe.test", "probe.test", mode="release")
        self.assertEqual(result.returncode, 0, result.stdout)
        paths = {line for line in result.stdout.splitlines() if line.startswith("probe.test ./.rodas-test.")}
        self.assertEqual(len(paths), 2)
        self.assertTrue(all(line.endswith(" release") for line in paths))
        self.assertTrue((owned / "keep").exists())
        self.assertEqual(list(self.directory.glob(".rodas-test.*")), [owned])

    def test_failure_stops_dispatch_and_keeps_diagnostics(self):
        for options in ([], ["--jobs", "2"]):
            with self.subTest(options=options):
                result = self.invoke(*options, "fail1.test", "fail2.test", "late.test")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("diagnostic for fail", result.stdout)
                self.assertNotIn("late.test", result.stdout)
                if not options:
                    self.assertNotIn("fail2.test", result.stdout)
                self.assertFalse(list(self.directory.glob(".rodas-test.*")))
        self.assertEqual(self.invoke("--jobs", "0", "probe.test").returncode, 2)

    def test_keep_going_reports_failure_after_all_fixtures(self):
        for jobs in ("1", "2"):
            result = self.invoke("--jobs", jobs, "--keep-going", "fail.test", "probe.test", "plain.test")
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("diagnostic for fail.test", result.stdout)
            self.assertIn("--- probe.test (exit 0)", result.stdout)
            self.assertIn("--- plain.test (exit 0)", result.stdout)

    def test_run_selection(self):
        (self.directory / "range.test").write_text("PROTOCOLTEST sample: PASS\n")
        result = self.invoke("--runs", "2..3", "range.test")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Verified 2 run(s)", result.stdout)
        self.assertEqual(self.invoke("--runs", "3..2", "range.test").returncode, 2)

    def test_rejects_conflicting_or_misplaced_verdicts(self):
        (self.directory / "mixed.test").write_text("PROTOCOLTEST sample: PASS\n")
        header = "Preparing for running configuration General, run #0...\n"
        passed = "PROTOCOLTEST sample: PASS\n"
        for output in (passed + header + passed, header + passed * 2,
                       header + passed + "PROTOCOLTEST sample: FAIL\n",
                       header + "PROTOCOLTEST other: PASS\n" + passed):
            with self.subTest(output=output):
                (self.directory / "mixed.test.output").write_text(output)
                result = self.invoke("mixed.test")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("unexpected run selection or verdict count, or conflicting verdict", result.stdout)

    def test_default_range_requires_one_completion_per_run(self):
        (self.directory / "probe.test").write_text("%extraargs: -r 2..3\n%contains: stdout\nFinished probe\n")
        first = "Preparing for running configuration General, run #2...\n"
        last = "Preparing for running configuration General, run #3...\n"
        marker = "Finished probe\n"
        output = self.directory / "probe.test.output"
        output.write_text(first + "0.82|Check.probe|" + marker + last + marker)
        result = self.invoke("probe.test")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Verified 2 run(s)", result.stdout)
        for text in (first + marker, last + marker + first + marker,
                     first + marker + last, first + marker * 2 + last,
                     first + marker + last + marker * 2, marker + first + marker + last + marker):
            with self.subTest(text=text):
                output.write_text(text)
                result = self.invoke("probe.test")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("unexpected run selection", result.stdout)

    def test_distinct_markers_follow_the_declared_run_order(self):
        first = "Preparing for running configuration General, run #2...\n"
        last = "Preparing for running configuration General, run #3...\n"
        for pattern in ("Checked layer {}", "PROTOCOLTEST program{}: PASS"):
            a, b = (pattern.format(i) + "\n" for i in (1, 0))
            (self.directory / "probe.test").write_text(
                f"%extraargs: -r 2..3\n%contains: stdout\n{a}\n%contains: stdout\n{b}")
            for args, text, expected in (([], first + a + last + b, 0),
                                         ([], first + b + last + a, 1),
                                         ([], first + a + last + a, 1),
                                         (["--runs", "3"], last + b, 0),
                                         (["--runs", "3"], last + a, 1)):
                with self.subTest(args=args, text=text):
                    (self.directory / "probe.test.output").write_text(text)
                    result = self.invoke(*args, "probe.test")
                    self.assertEqual(result.returncode, expected, result.stdout)
                    if expected:
                        self.assertIn("unexpected run selection", result.stdout)

    def test_expected_error_has_no_stdout_marker(self):
        (self.directory / "probe.test").write_text("%exitcode: 1\n%contains: stderr\nExpected error\n")
        (self.directory / "probe.test.output").write_text("Preparing for running configuration General, run #0...\n")
        for args in ([], ["--runs", "0"]):
            result = self.invoke(*args, "probe.test")
            self.assertEqual(result.returncode, 0, result.stdout)

    def test_profile_keeps_failed_and_successful_results_separate(self):
        profile = self.directory / "profile.jsonl"
        result = self.invoke("--jobs", "2", "--keep-going", "--profile", str(profile), "plain.test", "fail.test")
        self.assertEqual(result.returncode, 1, result.stdout)
        rows = [json.loads(line) for line in profile.read_text().splitlines()]
        self.assertCountEqual([(row["fixture"], row["exit"]) for row in rows],
                              [("plain.test", 0), ("fail.test", 1)])
        for row in rows:
            self.assertGreaterEqual(row["elapsed_s"], row["generate_s"] + row["build_s"])
            self.assertNotIn("startup_s", row)
        self.assertIn("diagnostic for fail.test", result.stdout)

    def test_profile_preserves_simulator_output_and_status(self):
        (self.directory / "bin").mkdir()
        self.tool("bin/rodas", 'cat "$1"\nexit "$2"\n')
        output = self.directory / "output"
        timing = self.directory / "timing"
        env = dict(os.environ, RODAS_ROOT=str(self.directory), RODAS_TIMING=str(timing))
        start = b"Running simulation...\n"
        complete = start + b"Calling finish() at end of Run #0...\n"
        for data, status in [(complete * 2, 0), (complete + start + b"failure", 7)]:
            output.write_bytes(data)
            result = subprocess.run([ROOT / "tests/profile-simulator", output, str(status)], env=env,
                                    stdout=subprocess.PIPE, timeout=10)
            self.assertEqual(result.stdout, data)
            self.assertEqual(result.returncode, status)
        success, interrupted = map(json.loads, timing.read_text().splitlines())
        self.assertEqual(success["finished_runs"], 2)
        self.assertGreaterEqual(success["simulation_s"], 0)
        self.assertIsNone(interrupted["simulation_s"])

    def test_longest_first_only_reorders_selected_fixtures(self):
        history = self.directory / "previous.jsonl"
        history.write_text("".join(json.dumps(dict(fixture=name, elapsed_s=seconds, exit=status)) + "\n"
                                   for name, seconds, status in [("gone.test", 9, 0), ("plain.test", 3, 0),
                                                                 ("probe.test", 4, 1)]))
        result = self.invoke("--jobs", "1", "--longest-first", str(history), "--durations", "current.jsonl",
                             "probe.test", "plain.test", "new.test", "plain.test")
        self.assertEqual(result.returncode, 0, result.stdout)
        rows = [json.loads(line) for line in (self.directory / "current.jsonl").read_text().splitlines()]
        self.assertEqual([row["fixture"] for row in rows], ["plain.test", "plain.test", "probe.test", "new.test"])
        self.assertTrue(all(row["elapsed_s"] > 0 and "generate_s" not in row for row in rows))
        self.assertNotEqual(self.invoke("--jobs", "1", "--durations", "current.jsonl", "new.test").returncode, 0)
