# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise the classification rules without changing the project's test register."""

import csv
import runpy
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

report = runpy.run_path(str(Path(__file__).resolve().parents[1] / "quality/report.py"))


class TestQuality(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.row = {
            "id": "sample",
            "file": "tests/unit/Foo.test",
            "verdict": "regression",
            "claim": "Two receptions",
            "reference": "Loopback scenario",
            "evidence": "Counts delivery at the receiver",
            "next_check": "",
        }

    def test_inventory(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        tracked = self.root / "tests/unit/Foo.test"
        tracked.parent.mkdir(parents=True)
        tracked.touch()
        subprocess.run(["git", "add", "tests"], cwd=self.root, check=True)
        new = {
            "examples/x/check.py",
            "showcases/x/check_replay.py",
            "tests/check-a.py",
            "python/x/test_trace.py",
            "tests/runner/trace_test.py",
            "tests/smoke",
        }
        for path in new | {"tests/helpers.py", "tests/.work/Copy.test"}:
            file = self.root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.touch()
        (self.root / ".gitignore").write_text(".work/\n")
        self.assertEqual(report["discover"](self.root), new | {self.row["file"]})

    def test_missing_and_obsolete(self):
        with self.assertRaisesRegex(ValueError, "Unclassified test: tests/new.test"):
            report["validate"]([], {"tests/new.test"})
        with self.assertRaisesRegex(ValueError, "Obsolete test path"):
            report["validate"]([self.row], set())

    def test_invalid_claims(self):
        for changes in (
            {"verdict": "pass"},
            {"evidence": ""},
            {"reference": "TBD"},
            {"verdict": "weak"},
            {"verdict": "unresolved", "next_check": "-"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                report["validate"]([self.row | changes], {self.row["file"]})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            report["validate"]([self.row, self.row], {self.row["file"]})

    def test_open_claims_take_priority(self):
        rows = [self.row]
        for verdict, rating in (
            ("supported", "mixed"),
            ("unresolved", "unresolved"),
            ("weak", "weak"),
        ):
            rows.append(self.row | {"verdict": verdict})
            self.assertEqual(report["rating"](rows), rating)

    def make_inventory(self):
        source = self.root / self.row["file"]
        source.parent.mkdir(parents=True)
        source.write_text("expect two frames")
        status = self.root / "tests/STATUS.md"
        status.write_text("Introduction\n" + report["MARKER"] + "\n")
        claims = self.root / "claims.csv"
        with claims.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=report["FIELDS"])
            writer.writeheader()
            writer.writerow(self.row)
        shutil.copy(
            Path(__file__).resolve().parents[1] / "quality/baseline.sha256", self.root
        )
        self.write_reviews([])
        return status, claims, {self.row["file"]}

    def write_reviews(self, rows):
        with (self.root / "reviews.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=report["REVIEW_FIELDS"])
            writer.writeheader()
            writer.writerows(rows)

    def review(self):
        return {
            "file": self.row["file"],
            "sha256": report["fingerprint"](self.root / self.row["file"], [self.row]),
            "difficulty": "routine",
            "context": "sample-review",
            "model": "gpt-6.1-terra",
            "effort": "high",
            "observation": "The received frame count is checked",
            "limit": "The frame payload is not inspected",
        }

    def test_baseline_requires_review_after_edit(self):
        self.make_inventory()
        path = self.row["file"]
        baseline = {path: self.review()["sha256"]}
        validate = report["validate_reviews"]
        validate(self.root, {path: [self.row]}, baseline, [])
        with self.assertRaisesRegex(ValueError, "Black-box review required"):
            validate(self.root, {path: [self.row | {"claim": "Changed"}]}, baseline, [])
        (self.root / path).write_text("expect three frames")
        with self.assertRaisesRegex(ValueError, "Black-box review required"):
            validate(self.root, {path: [self.row]}, baseline, [])
        validate(self.root, {path: [self.row]}, baseline, [self.review()])

    def test_new_and_changed_tests_need_review(self):
        args = self.make_inventory()
        status, claims, _ = args
        before = status.read_bytes()
        with self.assertRaisesRegex(ValueError, "Black-box review required"):
            report["update"](*args, write=True)
        self.assertEqual(status.read_bytes(), before)
        self.write_reviews([self.review()])
        report["update"](*args, write=True)
        report["update"](*args)
        (self.root / self.row["file"]).write_text("expect three frames")
        with self.assertRaisesRegex(ValueError, "Black-box review required"):
            report["update"](*args)
        self.write_reviews([self.review()])
        report["update"](*args)
        claims.write_text(
            claims.read_text().replace("Loopback scenario", "Broadcast scenario")
        )
        with self.assertRaisesRegex(ValueError, "Black-box review required"):
            report["update"](*args, write=True)

    def test_baseline_cannot_be_extended(self):
        args = self.make_inventory()
        with (self.root / "baseline.sha256").open("a") as stream:
            stream.write(f"{self.review()['sha256']}  {self.row['file']}\n")
        with self.assertRaisesRegex(ValueError, "initial baseline changed"):
            report["update"](*args, write=True)

    def test_incomplete_duplicate_and_obsolete_reviews(self):
        args = self.make_inventory()
        review = self.review()
        for rows, reason in [
            ([review | {"difficulty": "complex"}], "Unexpected reviewer"),
            ([review | {"difficulty": "unknown"}], "Unexpected reviewer"),
            ([review | {"context": ""}], "incomplete"),
            ([review | {"model": "other"}], "Unexpected reviewer"),
            ([review | {"effort": "medium"}], "Unexpected reviewer"),
            ([review | {"observation": ""}], "incomplete"),
            ([review | {"limit": "TBD"}], "incomplete"),
            ([review, review], "Duplicate review"),
            ([review, review | {"file": "other.test"}], "Reused review context"),
            ([review | {"file": "deleted.test"}], "Obsolete review"),
        ]:
            with (
                self.subTest(reason=reason),
                self.assertRaisesRegex(ValueError, reason),
            ):
                self.write_reviews(rows)
                report["update"](*args)

    def test_complex_review(self):
        args = self.make_inventory()
        review = self.review() | {
            "difficulty": "complex",
            "model": "gpt-6.2-sol",
            "effort": "medium",
        }
        self.write_reviews([review])
        report["update"](*args, write=True)
        self.write_reviews([review | {"effort": "high"}])
        with self.assertRaisesRegex(ValueError, "Unexpected reviewer"):
            report["update"](*args)

    def test_report_round_trip(self):
        args = self.make_inventory()
        status = args[0]
        self.write_reviews([self.review()])
        with self.assertRaisesRegex(ValueError, "Stale"):
            report["update"](*args)
        report["update"](*args, write=True)
        self.assertTrue(status.read_text().startswith("Introduction\n"))
        self.assertIn("[Foo.test](unit/Foo.test)", status.read_text())
        report["update"](*args)

    def test_push_checks_outgoing_tree(self):
        args = self.make_inventory()
        self.write_reviews([self.review()])
        report["update"](*args, write=True)
        project = Path(__file__).resolve().parents[2]
        quality = self.root / "tests/quality"
        quality.mkdir()
        for name in ("claims.csv", "reviews.csv", "baseline.sha256"):
            (self.root / name).rename(quality / name)
        shutil.copy(project / "tests/quality/report.py", quality)
        hooks = self.root / ".githooks"
        hooks.mkdir()
        shutil.copy(project / ".githooks/pre-push", hooks)

        def git(*args, check=True):
            return subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Tester",
                    "-c",
                    "user.email=test@example.org",
                    "-c",
                    "commit.gpgSign=false",
                    "-c",
                    "core.hooksPath=.githooks",
                    *args,
                ],
                cwd=self.root,
                capture_output=True,
                text=True,
                check=check,
            )

        git("init", "-q")
        git("init", "--bare", "-q", "remote.git")
        git("add", "tests", ".githooks")
        git("commit", "-qm", "Reviewed")
        source = self.root / self.row["file"]
        source.write_text("expect three frames")
        git("push", "remote.git", "HEAD:refs/heads/accepted")
        git("commit", "-qam", "Changed without review")
        source.write_text("expect two frames")
        result = git("push", "remote.git", "HEAD:refs/heads/rejected", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Black-box review required", result.stderr)
        self.assertEqual(
            git("ls-remote", "remote.git", "refs/heads/rejected").stdout, ""
        )
        git("push", "remote.git", ":refs/heads/accepted")
