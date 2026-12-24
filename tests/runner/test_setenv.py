"""Check Bash activation without requiring simulator installations."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ActivationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.omnet = self.home / "omnetpp-6.5.0"
        self.inet = self.home / "workspace/inet-4.8.0-osg"
        for root, variable, tool in [(self.omnet, "__omnetpp_root_dir", "opp_makemake"),
                                     (self.inet, "INET_ROOT", "inet")]:
            (root / "bin").mkdir(parents=True)
            (root / "bin" / tool).touch(mode=0o755)
            (root / "setenv").write_text(
                f'export {variable}="$(dirname "${{BASH_SOURCE[0]}}")"\n'
                f'export PATH="${variable}/bin:$PATH"\n')
        (self.omnet / "Version").write_text("omnetpp-6.5.0\n")
        (self.omnet / "Makefile.inc").touch()
        (self.inet / "bin/inet_version").write_text("#!/bin/sh\necho 4.8.0\n")
        (self.inet / "bin/inet_version").chmod(0o755)
        (self.inet / "src/inet").mkdir(parents=True)
        (self.inet / "src/inet/features.h").touch()
        (self.inet / "src/libINET.so").touch()

    def shell(self, script, **env):
        result = subprocess.run(["bash", "-euc", script], cwd=self.home, capture_output=True, text=True,
                                env=dict(HOME=str(self.home), PATH=os.defpath, ROOT=str(ROOT), **env))
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_defaults_and_repeated_activation(self):
        self.shell("""
            source "$ROOT/setenv"
            paths="$PATH:$OMNETPP_IMAGE_PATH:$PYTHONPATH"
            source "$ROOT/setenv"
            [[ $- == *u* && $PWD == "$HOME" && $paths == "$PATH:$OMNETPP_IMAGE_PATH:$PYTHONPATH" ]]
            [[ $(command -v rodas) == "$ROOT/bin/rodas" ]]
            [[ $(command -v inet) == "$HOME/workspace/inet-4.8.0-osg/bin/inet" ]]
            [[ $(command -v opp_makemake) == "$HOME/omnetpp-6.5.0/bin/opp_makemake" ]]
        """)

    def test_custom_paths_and_preloaded_debug_only_build(self):
        (self.inet / "src/libINET.so").rename(self.inet / "src/libINET_dbg.so")
        self.inet.rename(self.home / "inet")
        self.omnet.rename(self.home / "omnet")
        check = """
            source "$ROOT/setenv"
            [[ $INET_ROOT == "$HOME/inet" && $__omnetpp_root_dir == "$HOME/omnet" ]]
        """
        self.shell(check, OMNETPP_ROOT=str(self.home / "omnet"), INET_ROOT=str(self.home / "inet"))
        self.shell('source "$HOME/omnet/setenv" -q; source "$HOME/inet/setenv" -q\n' + check)

    def test_alternative_directory_and_inet_version(self):
        other = self.home / "workspace/inet-4.8.0"
        self.inet.rename(other)
        self.shell('source "$ROOT/setenv"; [[ $INET_ROOT == "$HOME/workspace/inet-4.8.0" ]]')
        (other / "bin/inet_version").write_text("#!/bin/sh\necho 4.7.0\n")
        result = self.shell('if source "$ROOT/setenv"; then exit 1; fi')
        self.assertIn("INET 4.8.0", result.stderr)

    def test_unavailable_or_incompatible_builds_leave_environment_unchanged(self):
        check = """
            old=$PATH
            if source "$ROOT/setenv"; then exit 1; fi
            [[ $- == *u* && $PATH == "$old" && -z ${RODAS_ROOT:-} ]]
        """
        self.assertIn("INET_ROOT", self.shell(check, INET_ROOT="/missing").stderr)
        (self.omnet / "Version").write_text("omnetpp-6.4.0\n")
        self.assertIn("OMNETPP_ROOT", self.shell(check, INET_ROOT=str(self.inet)).stderr)
        (self.omnet / "Version").write_text("omnetpp-6.5.0\n")
        (self.inet / "src/libINET.so").unlink()
        self.assertIn("INET_ROOT", self.shell(check, INET_ROOT=str(self.inet)).stderr)

    def test_same_version_on_a_different_commit_is_rejected(self):
        subprocess.run(["git", "init", "-q", self.inet], check=True)
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                        "commit", "-q", "--allow-empty", "-m", "development"], cwd=self.inet, check=True)
        result = self.shell('if source "$ROOT/setenv"; then exit 1; fi')
        self.assertIn("expected d32fbda9", result.stderr)

    def test_relative_override_survives_directory_change(self):
        self.shell("""
            source "$ROOT/setenv"
            cd /
            [[ $INET_ROOT == "$HOME/workspace/inet-4.8.0-osg" ]]
            [[ ${PYTHONPATH%%:*} == "$ROOT/python" ]]
            [[ $(command -v inet) == "$INET_ROOT/bin/inet" ]]
        """, INET_ROOT="workspace/inet-4.8.0-osg")

    def test_ngv_header_alone_is_not_the_prepared_framework(self):
        header = self.inet / "src/inet/physicallayer/wireless/ieee80211/mode/Ieee80211NgvMode.h"
        header.parent.mkdir(parents=True)
        header.touch()
        result = self.shell('if source "$ROOT/setenv"; then exit 1; fi')
        self.assertIn("prepare-inet", result.stderr)
