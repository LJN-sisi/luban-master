# -*- coding: utf-8 -*-
"""Drills: break a throw-away copy of the project on purpose and assert that the
expected check reports an error. A check that never fires is a check you cannot
trust, so this runs in CI next to the checks themselves.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import checks as C
from .checks import check_map
from .config import load
from .core import _copy_project


def _append(path: Path, text: str) -> None:
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


def _m_numbers(root: Path) -> None:
    _append(root / "build/paper_en.md", "\n\n额外数值 0.777。\n")


def _m_stale(root: Path) -> None:
    _append(root / "build/paper_en.md", "\n\nCurrent value 0.100 is still in use.\n")


def _m_links(root: Path) -> None:
    _append(root / "vault/notes/alpha.md", "\n[[no_such_page]]\n")


def _m_parity(root: Path) -> None:
    _append(root / "build/paper_en.md", "\n\n再次出现 0.042。\n")


def _m_numbering(root: Path) -> None:
    p = root / "build/paper_en.md"
    p.write_text(p.read_text(encoding="utf-8").replace("## 2. Results", "## 1. Results", 1),
                 encoding="utf-8")


def _m_provenance(root: Path) -> None:
    (root / "vault/data/results.csv").unlink()


def _m_typography(root: Path) -> None:
    _append(root / "build/paper_cn.md", "\n\n读 数 塌 缩。\n")


def _m_empties(root: Path) -> None:
    _append(root / "build/paper_en.md", "\n\n## 3. Fake\n\n<!-- sec:empty -->\n\n")


def _m_declarations(root: Path) -> None:
    p = root / "vault/meta/declarations.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["checks"] = int(d.get("checks", 0)) - 1
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


DRILLS = [
    ("numbers: unregistered value", _m_numbers, "numbers"),
    ("stale: superseded value without a marker", _m_stale, "stale"),
    ("links: missing wikilink target", _m_links, "links"),
    ("parity: number only in one language", _m_parity, "parity"),
    ("numbering: duplicated heading number", _m_numbering, "numbering"),
    ("provenance: deleted data file", _m_provenance, "provenance"),
    ("typography: spaces between CJK", _m_typography, "typography"),
    ("empties: empty section", _m_empties, "empties"),
    ("declarations: wrong count", _m_declarations, "declarations"),
]


def run(cfg) -> list[dict]:
    out = []
    for name, mutate, target in DRILLS:
        tmp = Path(tempfile.mkdtemp(prefix="auditpipe-drill-"))
        try:
            _copy_project(cfg, tmp)
            if cfg.build_script:
                script = tmp / cfg.build_script.relative_to(cfg.root)
                subprocess.run([sys.executable, str(script)], cwd=tmp,
                               capture_output=True, text=True)
            mutate(tmp)
            tcfg = load(tmp / cfg.path.name)
            findings = check_map()[target](tcfg)
            out.append({"name": name, "expect": target,
                        "caught": any(f.level == "error" for f in findings)})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return out
