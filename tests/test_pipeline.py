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
        self.assertIn("9 / 9", r.stdout)

    def test_7_report_writes_three_files(self):
        import json
        import tempfile

        tmp = Path(tempfile.mkdtemp(prefix="luban-rep-"))
        try:
            r = run("report", "--out", str(tmp))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for name in ("REPORT.html", "REPORT.md", "report.json"):
                self.assertTrue((tmp / name).exists(), name)
            d = json.loads((tmp / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(d["schema"], "audit-report/1")
            self.assertEqual(d["verdict"], "pass")
            self.assertEqual(len(d["checks"]), 11)
            self.assertEqual(len(d["artifacts"]), 3)
            self.assertEqual(d["stability"]["passes"], 3)
            self.assertTrue(d["stability"]["identical"])
            self.assertEqual(d["summary"]["freeze"], "match")
            h = (tmp / "REPORT.html").read_text(encoding="utf-8")
            self.assertIn("<!doctype html>", h)
            self.assertIn("AUDITED", h)
            self.assertIn("中文摘要", h)
            self.assertIn("Three cold starts", h)
            self.assertIn("What this does not establish", h)
            self.assertNotIn("src=", h)
            self.assertNotIn("<link", h)
            self.assertLess(len(h), 200_000)
            self.assertIn("class='seal pass'", h)
            self.assertIn("核查", h)
            self.assertNotIn("class='issues'", h)
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_8_report_fingerprint_is_deterministic(self):
        import json
        import tempfile

        tmp = Path(tempfile.mkdtemp(prefix="luban-det-"))
        try:
            (tmp / "a").mkdir()
            (tmp / "b").mkdir()
            self.assertEqual(run("report", "--out", str(tmp / "a")).returncode, 0)
            self.assertEqual(run("report", "--out", str(tmp / "b")).returncode, 0)
            a = json.loads((tmp / "a" / "report.json").read_text(encoding="utf-8"))
            b = json.loads((tmp / "b" / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(a["report_sha256"], b["report_sha256"])
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_9_failed_report_is_red(self):
        import json
        import shutil
        import tempfile

        tmp = Path(tempfile.mkdtemp(prefix="luban-fail-"))
        try:
            dest = tmp / "proj"
            shutil.copytree(EXAMPLE, dest)
            p = dest / "build" / "paper_en.md"
            p.write_text(p.read_text(encoding="utf-8") + "\n\n0.999\n", encoding="utf-8")
            out = tmp / "rep"
            # run() always uses the example config; point at the copy via -c
            import os
            env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
            r = subprocess.run(
                [sys.executable, "-m", "auditpipe.cli", "-c", str(dest / "audit.toml"),
                 "report", "--out", str(out)],
                cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                errors="replace", env=env,
            )
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            rep = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(rep["verdict"], "fail")
            self.assertTrue(rep["findings"])
            h = (out / "REPORT.html").read_text(encoding="utf-8")
            self.assertIn("FAILED", h)
            self.assertIn("Findings", h)
            self.assertIn("class='issues'", h)
            self.assertIn("unregistered number 0.999", h)
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
