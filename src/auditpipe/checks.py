# -*- coding: utf-8 -*-
"""The checks. Each check is a pure function: Config -> list[Finding].

Nine checks ship in the core, chosen because they catch the failure modes that
actually break a paper's trust chain:
  links, numbers, stale, parity, numbering, provenance, typography,
  declarations, empties
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .config import Config
from .util import MDLINK, WIKI, load_json, numbers, numbers3, read, sections


@dataclass(frozen=True)
class Finding:
    check: str
    message: str
    where: str = ""
    level: str = "error"


# --------------------------------------------------------------------------- #
# 0. source layer: is there a recorded run behind each claim?
# --------------------------------------------------------------------------- #
from . import evidence as _ev  # noqa: E402
from .util import sha256  # noqa: E402


def _claims(cfg: Config) -> list[dict]:
    if not (cfg.claims and cfg.claims.exists()):
        return []
    return load_json(cfg.claims).get("claims", [])


def _manifest(cfg: Config, run: str) -> dict | None:
    p = cfg.runs / run / "manifest.json"
    return load_json(p) if p.exists() else None


def check_evidence(cfg: Config) -> list[Finding]:
    out = [Finding("evidence", p) for p in _ev.verify_chain(cfg.runs)]
    index = {r.get("run"): r for r in _ev.read_index(cfg.runs)}
    for c in _claims(cfg):
        run = c.get("run")
        cid = c.get("id")
        if run not in index:
            out.append(Finding("evidence", f"claim {cid} has no recorded run ({run})"))
            continue
        m = _manifest(cfg, run)
        if m is None:
            continue  # already reported by verify_chain
        if m.get("status") != "success":
            out.append(Finding("evidence", f"claim {cid} points at a non-success run ({run})"))
        outs = {o["path"]: o["sha256"] for o in m.get("outputs", [])}
        path = c.get("output")
        if path and path not in outs:
            out.append(Finding("evidence", f"claim {cid} output {path} is not declared by the run"))
        elif path and (cfg.root / path).exists() and sha256(cfg.root / path) != outs[path]:
            out.append(Finding("evidence", f"output changed since the run was recorded: {path}"))
    return out


def _dig(obj, dotted: str):
    for key in dotted.split("."):
        if isinstance(obj, dict) and key in obj:
            obj = obj[key]
        else:
            return None
    return obj


def check_recompute(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    for c in _claims(cfg):
        cid, path, jp, val = c.get("id"), c.get("output"), c.get("json_path"), c.get("value")
        if not path or not jp or val is None:
            continue
        if not (cfg.root / path).exists():
            out.append(Finding("recompute", f"claim {cid}: output missing ({path})"))
            continue
        got = _dig(load_json(cfg.root / path), jp)
        if got is None:
            out.append(Finding("recompute", f"claim {cid}: path {jp} not found in {path}"))
            continue
        try:
            if abs(float(got) - float(val)) > 5e-4:
                out.append(Finding("recompute", f"claim {cid}: paper says {val}, run output says {got}"))
        except (TypeError, ValueError):
            if str(got) != str(val):
                out.append(Finding("recompute", f"claim {cid}: paper says {val}, run output says {got}"))
    return out


def check_spec(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    for c in _claims(cfg):
        m = _manifest(cfg, str(c.get("run")))
        if m is None:
            continue
        if c.get("spec_hash") != m.get("spec_hash"):
            out.append(Finding("spec", f"claim {c.get('id')} was measured under a different "
                                       f"definition than run {c.get('run')}"))
    return out


def check_conservation(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    if not cfg.runs.exists():
        return out
    for mpath in sorted(cfg.runs.glob("*/manifest.json")):
        m = load_json(mpath)
        counts = m.get("counts") or {}
        if not counts:
            continue
        total = int(counts.get("total", 0))
        used = int(counts.get("used", 0))
        excluded = counts.get("excluded") or {}
        n_ex = sum(int(v) for v in excluded.values())
        if total != used + n_ex:
            out.append(Finding("conservation", f"run {m.get('run_id')}: total {total} != "
                                               f"used {used} + excluded {n_ex}"))
    return out


def check_kinds(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    papers = "\n".join(read(p) for p in cfg.papers if p.exists())
    for c in _claims(cfg):
        kind = c.get("kind")
        if kind not in ("measured", "derived", "assumed"):
            out.append(Finding("kinds", f"claim {c.get('id')}: unknown kind {kind!r}"))
            continue
        if kind == "assumed" and str(c.get("value")) in papers:
            out.append(Finding("kinds", f"assumed claim {c.get('id')} ({c.get('value')}) "
                                        "appears in a paper"))
    return out


# --------------------------------------------------------------------------- #
# 1. links: every [[wikilink]] and relative markdown link resolves in the vault
# --------------------------------------------------------------------------- #
def check_links(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    if not cfg.vault.exists():
        return [Finding("links", f"vault not found: {cfg.vault}")]
    names = set()
    for p in cfg.vault.rglob("*"):
        if p.is_file():
            names.add(p.stem)
            names.add(p.name)
    for md in sorted(cfg.vault.rglob("*.md")):
        text = read(md)
        rel = md.relative_to(cfg.root).as_posix()
        for m in WIKI.finditer(text):
            t = m.group(1).strip()
            if t in names or (md.parent / (t + ".md")).exists():
                continue
            out.append(Finding("links", f"broken wikilink [[{t}]]", rel))
        for m in MDLINK.finditer(text):
            t = m.group(1).strip()
            if t.startswith(("http://", "https://", "#")):
                continue
            if not (md.parent / t).exists():
                out.append(Finding("links", f"broken link {t}", rel))
    return out


# --------------------------------------------------------------------------- #
# 2. numbers: every 3-decimal number in a paper is registered
# --------------------------------------------------------------------------- #
def registered_numbers(cfg: Config) -> set[str]:
    reg: set[str] = set()
    if cfg.locks and cfg.locks.exists():
        reg |= set(numbers3(read(cfg.locks)))
    if cfg.ledger and cfg.ledger.exists():
        reg |= {str(x) for x in load_json(cfg.ledger).get("locked", [])}
    reg |= {str(c.get("value")) for c in _claims(cfg) if c.get("value") is not None}
    return reg


def check_numbers(cfg: Config) -> list[Finding]:
    reg = registered_numbers(cfg)
    out: list[Finding] = []
    for paper in cfg.papers:
        if not paper.exists():
            out.append(Finding("numbers", "paper missing", str(paper)))
            continue
        for n in sorted(set(numbers3(read(paper)))):
            if n not in reg:
                out.append(Finding("numbers", f"unregistered number {n}", paper.name))
    return out


# --------------------------------------------------------------------------- #
# 3. stale: a superseded number must not appear without a history marker
# --------------------------------------------------------------------------- #
HISTORY_MARK = ("旧", "old", "superseded", "历史", "earlier")


def check_stale(cfg: Config) -> list[Finding]:
    if not (cfg.ledger and cfg.ledger.exists()):
        return []
    sup = load_json(cfg.ledger).get("superseded", {})
    out: list[Finding] = []
    for paper in cfg.papers:
        if not paper.exists():
            continue
        for i, line in enumerate(read(paper).splitlines(), 1):
            for old in sup:
                if old in line and not any(k in line for k in HISTORY_MARK):
                    out.append(Finding("stale", f"superseded value {old} appears without a history marker",
                                       f"{paper.name}:{i}"))
    return out


# --------------------------------------------------------------------------- #
# 4. parity: two language versions carry the same numbers in every section
# --------------------------------------------------------------------------- #
def check_parity(cfg: Config) -> list[Finding]:
    if len(cfg.papers) < 2:
        return []
    secs = []
    for p in cfg.papers:
        if not p.exists():
            return []
        secs.append(sections(read(p)))
    out: list[Finding] = []
    base = secs[0]
    for k in range(1, len(secs)):
        other = secs[k]
        only = sorted(set(base) ^ set(other))
        if only:
            out.append(Finding("parity", f"section set differs: {only}", cfg.papers[k].name))
        for name in sorted(set(base) & set(other)):
            a = sorted(numbers(base[name]))
            b = sorted(numbers(other[name]))
            if a != b:
                out.append(Finding("parity", f"numbers differ in [{name}]: {a} vs {b}",
                                   cfg.papers[k].name))
    return out


# --------------------------------------------------------------------------- #
# 5. numbering: H2 and caption numbers are sequential and unique
# --------------------------------------------------------------------------- #
H2 = re.compile(r"^##\s+(\d+)\.\s+\S", re.M)




def check_numbering(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    for paper in cfg.papers:
        if not paper.exists():
            continue
        text = read(paper)
        h2 = H2.findall(text)
        if [int(x) for x in h2] != list(range(1, len(h2) + 1)):
            out.append(Finding("numbering", f"H2 numbers not sequential: {h2}", paper.name))
        for kind, pat in (("figure", r"\*\*(?:Figure|图)\s*(\d+)\*\*"),
                          ("table", r"\*\*(?:Table|表)\s*(\d+)\*\*")):
            seq = [int(x) for x in re.findall(pat, text)]
            if seq and seq != list(range(1, len(seq) + 1)):
                out.append(Finding("numbering", f"{kind} captions not sequential: {seq}", paper.name))
    return out


# --------------------------------------------------------------------------- #
# 6. provenance: each declared source exists and is referenced in the paper
# --------------------------------------------------------------------------- #
def check_provenance(cfg: Config) -> list[Finding]:
    if not (cfg.sources and cfg.sources.exists()):
        return []
    spec = load_json(cfg.sources)
    papers_text = "\n".join(read(p) for p in cfg.papers if p.exists())
    out: list[Finding] = []
    for key, item in spec.items():
        for field in ("data", "script"):
            rel = item.get(field)
            if rel and not (cfg.root / rel).exists():
                out.append(Finding("provenance", f"missing {field} for {key}: {rel}"))
        if key not in papers_text:
            out.append(Finding("provenance", f"source id {key} is never referenced in the papers"))
    return out


# --------------------------------------------------------------------------- #
# 7. typography: no double separators, no spaces between CJK, no ASCII punct
# --------------------------------------------------------------------------- #
CJK = r"\u4e00-\u9fff"
CJK_SPACE = re.compile(r"[" + CJK + r"]\s+[" + CJK + r"]")
CJK_ASCII = re.compile(r"[" + CJK + r"][,;:!?]|[,;:!?][" + CJK + r"]")
SEP = re.compile(r"^---\s*$")


def check_typography(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    for paper in cfg.papers:
        if not paper.exists():
            continue
        lines = read(paper).splitlines()
        for i in range(1, len(lines)):
            if SEP.match(lines[i].strip()) and SEP.match(lines[i - 1].strip()):
                out.append(Finding("typography", "double separator", f"{paper.name}:{i + 1}"))
        for i, line in enumerate(lines, 1):
            if CJK_SPACE.search(line):
                out.append(Finding("typography", "space between CJK characters",
                                   f"{paper.name}:{i}"))
            if CJK_ASCII.search(line):
                out.append(Finding("typography", "ASCII punctuation next to CJK",
                                   f"{paper.name}:{i}"))
    return out


# --------------------------------------------------------------------------- #
# 8. declarations: what the paper says about itself matches reality
# --------------------------------------------------------------------------- #
def check_declarations(cfg: Config) -> list[Finding]:
    if not (cfg.declarations and cfg.declarations.exists()):
        return []
    d = load_json(cfg.declarations)
    out: list[Finding] = []
    if "checks" in d and int(d["checks"]) != len(CHECKS):
        out.append(Finding("declarations",
                           f"declared {d['checks']} checks, actual {len(CHECKS)}"))
    if "sections" in d and cfg.papers and cfg.papers[0].exists():
        actual = len(sections(read(cfg.papers[0])))
        if int(d["sections"]) != actual:
            out.append(Finding("declarations",
                               f"declared {d['sections']} sections, actual {actual}"))
    return out


# --------------------------------------------------------------------------- #
# 9. empties: no section is empty or a stub
# --------------------------------------------------------------------------- #
MIN_SECTION_CHARS = 30


def check_empties(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    for paper in cfg.papers:
        if not paper.exists():
            continue
        for name, body in sections(read(paper)).items():
            if len(body.strip()) < MIN_SECTION_CHARS:
                out.append(Finding("empties", f"section [{name}] is empty or a stub",
                                   paper.name))
    return out


CHECKS: list[tuple[str, object]] = [
    ("evidence", check_evidence),
    ("recompute", check_recompute),
    ("spec", check_spec),
    ("conservation", check_conservation),
    ("kinds", check_kinds),
    ("links", check_links),
    ("numbers", check_numbers),
    ("stale", check_stale),
    ("parity", check_parity),
    ("numbering", check_numbering),
    ("provenance", check_provenance),
    ("typography", check_typography),
    ("declarations", check_declarations),
    ("empties", check_empties),
]


def check_map() -> dict[str, object]:
    return dict(CHECKS)
