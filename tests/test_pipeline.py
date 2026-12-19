# -*- coding: utf-8 -*-
"""End-to-end tests on the example project. No third-party dependencies."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "mini_vault"
CONFIG = EXAMPLE / "audit.toml"


def run(*args):
    return subprocess.run(
        [sys.executable, "-m", "auditpipe.cli", "-c", str(CONFIG), *args],
        cwd=ROOT, capture_output=True, text=True,
    )


def setUpModule():
    subprocess.run([sys.executable, str(EXAMPLE / "vault" / "build.py")], check=True)


class TestMiniVault(unittest.TestCase):
    def test_1_check(self):
        r = run("check")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_2_coldstart(self):
        r = run("coldstart")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_3_stability(self):
        r = run("stability")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_4_freshness(self):
        r = run("freshness")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_5_freeze_cycle(self):
        self.assertEqual(run("freeze", "--note", "ci").returncode, 0)
        r = run("freeze", "--verify")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_6_drills_all_fire(self):
        r = run("drill")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("14 / 14", r.stdout)


if __name__ == "__main__":
    unittest.main()
