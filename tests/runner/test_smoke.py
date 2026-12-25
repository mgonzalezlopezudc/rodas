"""Run smoke orchestration with a stand-in that emits the requested scalars."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest


class SmokeTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        script = Path(__file__).resolve().parents[1] / "smoke"
        (self.root / "tests").mkdir()
        self.script = shutil.copy(script, self.root / "tests")
        scalars = []
        for line in script.read_text().splitlines():
            if line.strip().startswith("expect_scalar "):
                scalars.append("scalar " + " ".join(shlex.split(line)[2:]))
            if line.startswith("queue "):
                (self.root / line.split()[1]).mkdir(parents=True, exist_ok=True)
        (self.root / "scalars").write_text("\n".join(scalars) + "\n")
        (self.root / "setenv").write_text(r"""
export INET_ROOT=$root
rodas() {
    local config=$5 dir=${8#--result-dir=}
    if [[ $config == Profile2 ]]; then
        echo "ITS-G5 profile 2 requires NGV PHY support"
        return 1
    fi
    mkdir -p "$dir"
    if [[ $config == "$FAIL" ]]; then echo "failed $config"; return 1; fi
    if [[ $SYNC == yes ]]; then
        # The first and third scenarios must both start before either
        # returns. Older Bash can only wait for the first two to overlap.
        local peer=PassiveBus
        if (( BASH_VERSINFO[0] < 5 || BASH_VERSINFO[0] == 5 && BASH_VERSINFO[1] < 1 )); then
            peer=IsoTpClassicalCan
        fi
        if [[ $config == ClassicalCanArbitration || $config == "$peer" ]]; then
            if [[ $config == "$peer" ]]; then peer=ClassicalCanArbitration; fi
            touch "$dir/ready"
            for attempt in {1..100}; do
                if [[ -f "$output/$peer/ready" ]]; then break; fi
                sleep 0.02
            done
            [[ -f "$output/$peer/ready" ]] || { echo "$config timed out waiting for $peer" >&2; return 1; }
            touch "$root/$config.synced"
        fi
    fi
    if [[ $config == "$MISSING" ]]; then return 0; fi
    cp "$root/scalars" "$dir/$config-#0.sca"
}
""")

    def invoke(self, *args, fail="", missing="", sync="no"):
        return subprocess.run([self.script, *args], env=dict(os.environ, FAIL=fail, MISSING=missing, SYNC=sync),
                              capture_output=True, text=True, timeout=15)

    def test_parallel_preserves_output(self):
        serial = self.invoke()
        parallel = self.invoke("--jobs", "2", sync="yes")
        self.assertEqual(serial.returncode, 0, serial.stderr)
        self.assertEqual(parallel.returncode, 0, parallel.stdout + parallel.stderr)
        self.assertEqual(serial.stdout, parallel.stdout)
        self.assertEqual(len(list(self.root.glob("*.synced"))), 2)

    def test_large_worker_limit(self):
        result = self.invoke("--jobs", str(2**64))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_failure_and_missing_results(self):
        failed = self.invoke("--jobs", "4", fail="PassiveBus")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("failed PassiveBus", failed.stdout)
        self.assertNotEqual(self.invoke("--jobs", "2", missing="Outage").returncode, 0)
        self.assertEqual(self.invoke("--jobs", "0").returncode, 2)
