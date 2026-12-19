# -*- coding: utf-8 -*-
"""Build the mini paper (EN + CN) and one deterministic figure from the section parts.

Everything the pipeline checks is produced here, from files that are under version
control: no hand-edited numbers in the final paper.
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent          # vault/
ROOT = HERE.parent                              # example root
OUT = ROOT / "build"


def png(path: Path, w: int = 8, h: int = 8) -> None:
    """Write a tiny deterministic PNG (no third-party dependency)."""
    raw = b""
    for y in range(h):
        raw += b"\x00" + bytes([(x * (y + 1)) % 256 for x in range(w * 3)])

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    blob = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)


def assemble(lang: str, title: str) -> str:
    parts = sorted((HERE / "sections" / lang).glob("*.md"))
    body = "\n\n".join(p.read_text(encoding="utf-8").strip() for p in parts)
    return f"# {title}\n\n{body}\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "paper_en.md").write_text(assemble("en", "Mini paper (EN)"), encoding="utf-8")
    (OUT / "paper_cn.md").write_text(assemble("cn", "迷你论文（中文）"), encoding="utf-8")
    png(OUT / "figures" / "fig1.png")
    print("built", OUT)


if __name__ == "__main__":
    main()
