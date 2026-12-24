# SPDX-License-Identifier: LGPL-3.0-or-later

import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from rodas.automotive.scave import Exporter


class ExportTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.tool = root / "opp_scavetool"
        self.tool.write_text("#!/bin/sh\necho export >> \"$0.calls\"\necho ok > \"$7\"\n")
        self.tool.chmod(0o755)
        self.calls = root / "opp_scavetool.calls"
        self.output = root / "observations.csv"
        self.receipt = root / "observations.csv.json"
        self.scalar, self.vector, self.index = [root / f"case.{ext}" for ext in ("sca", "vec", "vci")]
        for path in (self.scalar, self.vector, self.index):
            path.write_text("first")
        env = patch.dict(os.environ, PATH=str(root))
        env.start()
        self.addCleanup(env.stop)

    def read(self, query="name"):
        with Exporter().open(self.output, [self.scalar, self.vector], query) as stream:
            self.assertEqual(stream.read(), "ok\n")
        return len(self.calls.read_text().splitlines())

    def test_only_matching_content_is_reused(self):
        self.assertEqual(self.read(), 1)
        self.assertEqual(self.read(), 1)
        for count, path in enumerate((self.scalar, self.vector, self.index, self.output, self.receipt), 2):
            stamp = path.stat().st_mtime_ns
            path.write_text("other")
            os.utime(path, ns=(stamp, stamp))
            self.assertEqual(self.read(), count)
        self.assertEqual(self.read("new filter"), 7)
        self.tool.write_text(self.tool.read_text() + "# rebuilt\n")
        self.assertEqual(self.read("new filter"), 8)
        self.vector.unlink()
        with self.assertRaises(FileNotFoundError):
            self.read("new filter")

    def test_failure_does_not_replace_a_good_export(self):
        self.read()
        with self.assertRaises(ValueError):
            with Exporter().open(self.output, [self.vector], "other"):
                raise ValueError("invalid vector")
        self.assertEqual(self.read(), 2)
        self.tool.write_text("#!/bin/sh\nexit 1\n")
        with self.assertRaises(subprocess.CalledProcessError):
            self.read()
        self.assertEqual(self.output.read_text(), "ok\n")

    def test_index_regeneration_and_vector_timestamp(self):
        self.read()
        stamp = self.vector.stat().st_mtime_ns + 1000000000
        os.utime(self.vector, ns=(stamp, stamp))
        self.assertEqual(self.read(), 2)
        self.index.unlink()
        with Exporter().open(self.output, [self.scalar, self.vector], "name"):
            self.index.write_text("rebuilt")
        self.assertFalse(self.receipt.exists())
        self.assertEqual(self.read(), 4)
