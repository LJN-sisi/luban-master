# -*- coding: utf-8 -*-
"""Configuration: everything a project-specific path or name lives in audit.toml."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    path: Path
    root: Path
    vault: Path
    build: Path
    papers: tuple[Path, ...]
    locks: Path | None
    ledger: Path | None
    sources: Path | None
    declarations: Path | None
    runs: Path
    claims: Path | None
    build_script: Path | None
    artifacts: tuple[Path, ...]
    stability_file: Path
    freeze_file: Path
    reports_dir: Path
    checks_enabled: tuple[str, ...]


def _p(root: Path, value: str | None) -> Path | None:
    if not value:
        return None
    q = Path(value)
    return q if q.is_absolute() else (root / q)


def load(config_path: str | os.PathLike = "audit.toml") -> Config:
    """Read audit.toml. All relative paths resolve against the config's directory."""
    path = Path(config_path).resolve()
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    root = path.parent
    p = data.get("paths", {})
    s = data.get("state", {})
    st = data.get("stability", {})
    return Config(
        path=path,
        root=root,
        vault=_p(root, p.get("vault", "vault")),
        build=_p(root, p.get("build", "build")),
        papers=tuple(_p(root, v) for v in p.get("papers", [])),
        locks=_p(root, p.get("locks")),
        ledger=_p(root, p.get("ledger")),
        sources=_p(root, p.get("sources")),
        declarations=_p(root, p.get("declarations")),
        runs=_p(root, p.get("runs", "runs")),
        claims=_p(root, p.get("claims")),
        build_script=_p(root, data.get("build", {}).get("script")),
        artifacts=tuple(_p(root, v) for v in st.get("artifacts", [])),
        stability_file=_p(root, s.get("stability", "state/stability.json")),
        freeze_file=_p(root, s.get("freeze", "state/freeze.json")),
        reports_dir=_p(root, s.get("reports", "reports")),
        checks_enabled=tuple(data.get("checks", {}).get("enabled", [])),
    )
