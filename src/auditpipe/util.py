# -*- coding: utf-8 -*-
"""Small helpers shared by checks and the runner."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

# any decimal number (used for cross-language parity)
NUM = re.compile(r"(?<![\w.])(\d+\.\d+)(?!\w)")
# a number with exactly three decimals (used for the "no unregistered number" rule)
NUM3 = re.compile(r"(?<![\w.])(\d+\.\d{3})(?!\w)")
WIKI = re.compile(r"!?\[\[([^\]|#]+)(?:[#|][^\]]*)?\]\]")
MDLINK = re.compile(r"\]\(([^)\s]+)\)")
SEC = re.compile(r"<!--\s*sec:([A-Za-z0-9_.-]+)\s*-->")


def read(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8", errors="replace")


def sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def numbers(text: str) -> list[str]:
    return NUM.findall(text)


def numbers3(text: str) -> list[str]:
    return NUM3.findall(text)


def load_json(path: str | Path):
    return json.loads(read(path))


def sections(text: str) -> dict[str, str]:
    """Split a paper at <!-- sec:NAME --> markers. Returns {name: body}."""
    parts = SEC.split(text)
    out = {}
    for i in range(1, len(parts), 2):
        out[parts[i]] = parts[i + 1]
    return out
