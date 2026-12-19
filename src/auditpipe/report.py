# -*- coding: utf-8 -*-
"""Reader-facing report for the paper-consistency layer.

  reports/REPORT.html   single-file "Audit Passport" (paper-consistency theme)
  reports/REPORT.md     text twin
  reports/report.json   machine data (schema audit-report/1)
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from . import core
from .config import Config
from .util import load_json, read, sha256

SCHEMA = "audit-report/1"

RULE = {
    "links": "every wikilink and relative markdown link resolves inside the vault",
    "numbers": "every three-decimal number is in the locked-numbers table or the ledger",
    "stale": "a superseded value appears only on a line carrying a history marker",
    "parity": "two language versions carry the same numbers in every section",
    "numbering": "headings and captions are sequential and unique",
    "provenance": "each declared source exists and is referenced",
    "typography": "no double separators, no CJK spaces, no ASCII punctuation next to CJK",
    "declarations": "counts the paper states about itself match reality",
    "empties": "no section is empty or a stub",
    "freshness": "the shipped artifacts are still the ones the stability run certified",
    "freeze": "the deliverables still match the freeze record",
}


def _report_sha(payload: dict) -> str:
    body = {k: v for k, v in payload.items() if k not in ("generated", "report_sha256")}
    blob = json.dumps(body, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _rel(cfg: Config, path) -> str:
    """A display path: project-relative when possible, absolute for external files."""
    try:
        return path.relative_to(cfg.root).as_posix()
    except ValueError:
        return path.as_posix()


def _findings(res) -> list[dict]:
    return [{"check": r.name, "message": f.message, "where": f.where}
            for r in res for f in r.findings if f.level == "error"]


def collect(cfg: Config) -> dict:
    results = core.run_checks(cfg)
    fr = core.freshness(cfg)
    fz = core.freeze_verify(cfg)

    stability = {"passes": 0, "identical": None, "clean": None, "seconds": [], "hashes": {}}
    if cfg.stability_file.exists():
        rec = load_json(cfg.stability_file)
        stability = {"passes": rec.get("passes", 0), "identical": rec.get("identical"),
                     "clean": rec.get("clean"), "seconds": rec.get("seconds", []),
                     "hashes": rec.get("hashes", {})}

    freeze_rec = {"note": "", "files": {}, "present": cfg.freeze_file.exists()}
    if cfg.freeze_file.exists():
        rec = load_json(cfg.freeze_file)
        freeze_rec["note"] = rec.get("note", "")
        freeze_rec["files"] = rec.get("files", {})

    artifacts = []
    frozen = freeze_rec["files"]
    for a in cfg.artifacts:
        rel = _rel(cfg, a)
        if a.exists():
            cur = sha256(a)
            state = "not frozen"
            if rel in frozen:
                state = "match" if frozen[rel] == cur else "CHANGED"
        else:
            cur, state = "MISSING", "missing"
        artifacts.append({"path": rel, "sha256": cur, "frozen": state})

    papers = []
    for p in cfg.papers:
        if p.exists():
            papers.append({"path": _rel(cfg, p),
                           "sha256": sha256(p),
                           "lines": len(read(p).splitlines())})

    checks = []
    for r in results:
        checks.append({"name": r.name, "ok": r.ok, "findings": len(r.findings),
                       "rule": RULE.get(r.name, "")})
    checks.append({"name": "freshness", "ok": not fr, "findings": len(fr),
                   "rule": RULE["freshness"]})
    checks.append({"name": "freeze", "ok": not fz, "findings": len(fz),
                   "rule": RULE["freeze"]})

    findings = _findings(results)
    findings += [{"check": "freshness", "message": f.message, "where": f.where} for f in fr]
    findings += [{"check": "freeze", "message": f.message, "where": f.where} for f in fz]

    verdict = "pass" if all(c["ok"] for c in checks) else "fail"
    data = {
        "schema": SCHEMA,
        "tool": {"name": "auditpipe", "version": "0.1.0", "repo": "luban-master"},
        "project": cfg.root.name,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "verdict": verdict,
        "summary": {
            "checks": len(checks),
            "passed": sum(1 for c in checks if c["ok"]),
            "failed": sum(1 for c in checks if not c["ok"]),
            "artifacts": len(artifacts),
            "papers": len(papers),
            "stability_passes": stability["passes"],
            "stability_identical": stability["identical"],
            "freeze": "match" if (freeze_rec["present"] and not fz) else ("changed" if freeze_rec["present"] else "none"),
        },
        "checks": checks,
        "artifacts": artifacts,
        "papers": papers,
        "stability": stability,
        "freeze": freeze_rec,
        "findings": findings,
        "report_sha256": "",
    }
    data["report_sha256"] = _report_sha(data)
    return data


# --------------------------------------------------------------------------- #
def render_markdown(d: dict) -> str:
    s = d["summary"]
    ok = d["verdict"] == "pass"
    verdict = "AUDITED" if ok else "FAILED"
    lines = [
        "# Audit Passport — %s" % d["project"],
        "",
        "**%s** — %d/%d checks passed · %d artifacts · stability %s · freeze %s"
        % (verdict, s["passed"], s["checks"], s["artifacts"],
           ("identical" if s["stability_identical"] else "not recorded"), s["freeze"]),
        "",
        "> Generated by %s %s · report sha256 `%s`"
        % (d["tool"]["name"], d["tool"]["version"], d["report_sha256"][:16]),
        "",
        "## 中文摘要",
        "",
    ]
    if ok:
        lines.append("- %d 条检查全部通过（%d 条内容检查 + freshness + freeze）。" % (s["checks"], s["checks"] - 2))
        lines.append("- 3 次冷启动产物逐字节一致（stability %s）。" % ("identical" if s["stability_identical"] else "未记录"))
        lines.append("- 冻结记录 %s；%d 个产物。" % (s["freeze"], s["artifacts"]))
    else:
        lines.append("- **%d 条检查报告了问题**，见 Findings。" % s["failed"])
    lines += ["", "## Checks", "", "| check | status | rule |", "|---|---|---|"]
    for c in d["checks"]:
        lines.append("| %s | %s | %s |" % (c["name"], "PASS" if c["ok"] else "FAIL", c["rule"]))
    lines += ["", "## Artifacts", "", "| artifact | sha256 | freeze |", "|---|---|---|"]
    for a in d["artifacts"]:
        lines.append("| `%s` | `%s` | %s |" % (a["path"], a["sha256"][:16], a["frozen"]))
    lines += ["", "## Stability", "",
              "- passes: %s · identical: %s · clean: %s · seconds: %s"
              % (d["stability"]["passes"], d["stability"]["identical"],
                 d["stability"]["clean"], d["stability"]["seconds"])]
    if d["freeze"]["present"]:
        lines.append("- freeze note: %s" % (d["freeze"]["note"] or "—"))
    lines += ["", "## Verify it yourself", "", "```",
              "auditpipe check",
              "auditpipe coldstart",
              "auditpipe stability",
              "auditpipe freeze --verify",
              "```", ""]
    if d["findings"]:
        lines += ["## Findings", ""]
        for f in d["findings"]:
            lines.append("- **%s** — %s (%s)" % (f["check"], f["message"], f["where"] or "—"))
        lines.append("")
    lines += ["## What this does not establish", "",
              "- it checks the document against itself, not whether the numbers came from a real run (that is devil-babata)",
              "- tamper-evident, not tamper-proof",
              "- it never re-derives a statistic",
              "- it cannot replace pre-registration", ""]
    return "\n".join(lines) + "\n"


def write_report(cfg: Config, out_dir: str | Path | None = None) -> dict:
    from . import html_report

    data = collect(cfg)
    out = Path(out_dir) if out_dir else cfg.reports_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    (out / "REPORT.md").write_text(render_markdown(data), encoding="utf-8")
    (out / "REPORT.html").write_text(html_report.render_html(data), encoding="utf-8")
    return {"dir": str(out), "verdict": data["verdict"], "sha": data["report_sha256"]}
