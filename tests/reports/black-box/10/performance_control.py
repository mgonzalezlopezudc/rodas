# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check that a debug mismatch cannot suppress the release comparison."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    source = Path("tests/performance.py").read_text()
    condition = 'if old.get("workload") != run["workload"]:'
    if source.count(condition) != 1:
        raise ValueError("Expected one workload check")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        runner = root / "runner"
        runner.mkdir()
        test = runner / "test_performance.py"
        shutil.copyfile("tests/runner/test_performance.py", test)
        (root / "performance.py").write_text(source.replace(
            condition, 'if prior["debug"]["workload"] != current["debug"]["workload"]:'))
        result = subprocess.run([sys.executable, "-m", "unittest", str(test.relative_to(root))],
                                cwd=root, capture_output=True, text=True)
        if result.returncode != 1 or "AssertionError: '| release native | 2.000 | -50.0% |' not found" not in result.stderr:
            raise RuntimeError(result.stderr)
        print("python-NE02 rejected a release comparison suppressed by a debug mismatch")


if __name__ == "__main__":
    main()
