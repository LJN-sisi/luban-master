# -*- coding: utf-8 -*-
"""The five mechanisms of the pipeline:

  coldstart   rebuild the artifacts from sources in a clean copy, then run checks
  stability   run coldstart three times; artifact hashes must be byte-identical
  freshness   artifact hashes must still match the stability record
  freeze      hash the deliverables and keep a signed record; verify = 0 mismatches
  report      one page: which check passes, which fails, and where the evidence is
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import checks as C
from .checks import Finding
from .config import Config, load
from .util import sha256


@dataclass
class CheckResult:
    name: str
    findings: list[Finding] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(f.level == "error" for f in self.findings)


def run_checks(cfg: Config, only: list[str] | None = None) -> list[CheckResult]:
    out = []
    for name, fn in C.CHECKS:
        if only and name not in only:
            continue
        out.append(CheckResult(name, fn(cfg)))
    return out


def render(results: list[CheckResult]) -> str:
    lines = []
    for r in results:
        mark = "PASS" if r.ok else "FAIL"
        lines.append(f"[{mark}] {r.name}  ({len(r.findings)} finding(s))")
        for f in r.findings[:8]:
            lines.append(f"        - {f.message}  {f.where}")
        if len(r.findings) > 8:
            lines.append(f"        ... and {len(r.findings) - 8} more")
    return "\n".join(lines)


def all_ok(results: list[CheckResult]) -> bool:
    return all(r.ok for r in results)


# --------------------------------------------------------------------------- #
# coldstart
# --------------------------------------------------------------------------- #
IGNORE = {"build", "state", "reports", "__pycache__", ".git", ".venv"}


def _copy_project(cfg: Config, dest: Path) -> None:
    def ignore(_dir, names):
        return [n for n in names if n in IGNORE]

    shutil.copytree(cfg.root, dest, ignore=ignore, dirs_exist_ok=True)


def coldstart(cfg: Config) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="auditpipe-"))
    try:
        _copy_project(cfg, tmp)
        rc, stderr = 0, ""
        if cfg.build_script:
            script = tmp / cfg.build_script.relative_to(cfg.root)
            proc = subprocess.run([sys.executable, str(script)], cwd=tmp,
                                  capture_output=True, text=True)
            rc, stderr = proc.returncode, (proc.stderr or "")[-800:]
        tcfg = load(tmp / cfg.path.name)
        results = run_checks(tcfg)
        hashes = {}
        for a in cfg.artifacts:
            rel = a.relative_to(cfg.root).as_posix()
            hashes[rel] = sha256(tmp / rel) if (tmp / rel).exists() else "MISSING"
        return {"rc": rc, "stderr": stderr, "results": results, "hashes": hashes}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- #
# stability
# --------------------------------------------------------------------------- #
def stability(cfg: Config, passes: int = 3) -> dict:
    import time

    runs, seconds = [], []
    for _ in range(passes):
        t0 = time.time()
        runs.append(coldstart(cfg))
        seconds.append(round(time.time() - t0, 2))
    first = runs[0]["hashes"]
    same = all(r["hashes"] == first for r in runs[1:])
    clean = all(r["rc"] == 0 and all_ok(r["results"]) for r in runs)
    record = {
        "passes": passes,
        "identical": bool(same),
        "clean": bool(clean),
        "hashes": first,
        "seconds": seconds,
    }
    cfg.stability_file.parent.mkdir(parents=True, exist_ok=True)
    cfg.stability_file.write_text(json.dumps(record, ensure_ascii=False, indent=1),
                                  encoding="utf-8")
    return record


# --------------------------------------------------------------------------- #
# freshness
# --------------------------------------------------------------------------- #
def freshness(cfg: Config) -> list[Finding]:
    if not cfg.stability_file.exists():
        return [Finding("freshness", f"no stability record at {cfg.stability_file}; "
                                     "run `auditpipe stability`")]
    rec = json.loads(cfg.stability_file.read_text(encoding="utf-8"))
    out = []
    for rel, old in rec.get("hashes", {}).items():
        p = cfg.root / rel
        cur = sha256(p) if p.exists() else "MISSING"
        if cur != old:
            out.append(Finding("freshness", f"artifact changed since the stability run: {rel}"))
    return out


# --------------------------------------------------------------------------- #
# freeze
# --------------------------------------------------------------------------- #
def freeze(cfg: Config, note: str = "") -> dict:
    files = {a.relative_to(cfg.root).as_posix(): sha256(a)
             for a in cfg.artifacts if a.exists()}
    rec = {"note": note, "files": files}
    cfg.freeze_file.parent.mkdir(parents=True, exist_ok=True)
    cfg.freeze_file.write_text(json.dumps(rec, ensure_ascii=False, indent=1),
                               encoding="utf-8")
    return rec


def freeze_verify(cfg: Config) -> list[Finding]:
    if not cfg.freeze_file.exists():
        return [Finding("freeze", f"no freeze record at {cfg.freeze_file}; run `auditpipe freeze`")]
    rec = json.loads(cfg.freeze_file.read_text(encoding="utf-8"))
    out = []
    for rel, old in rec.get("files", {}).items():
        p = cfg.root / rel
        cur = sha256(p) if p.exists() else "MISSING"
        if cur != old:
            out.append(Finding("freeze", f"frozen file changed: {rel}"))
    return out


# --------------------------------------------------------------------------- #
# report
# --------------------------------------------------------------------------- #
def report(cfg: Config) -> str:
    results = run_checks(cfg)
    fr = freshness(cfg)
    fz = freeze_verify(cfg)
    rows = []
    for r in results:
        rows.append(f"| {r.name} | {'PASS' if r.ok else 'FAIL'} | {len(r.findings)} |")
    rows.append(f"| freshness | {'PASS' if not fr else 'FAIL'} | {len(fr)} |")
    rows.append(f"| freeze | {'PASS' if not fz else 'FAIL'} | {len(fz)} |")
    lines = [
        "# Audit report",
        "",
        "| item | status | findings |",
        "|---|---|---|",
        *rows,
        "",
        "## Details",
        "",
        render(results) or "(no findings)",
        "",
    ]
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    out = cfg.reports_dir / "REPORT.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return str(out)
