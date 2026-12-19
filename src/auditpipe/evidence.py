# -*- coding: utf-8 -*-
"""Layer 1: evidence that a claim was produced by a real run.

A run is recorded once, in `runs/<run_id>/manifest.json`, and the manifest is
listed in an append-only hash chain (`runs/index.jsonl`, head in `runs/HEAD`).
`record_run` is the single writer: it hashes what went in and what came out and
links the record to the previous one, so later edits are visible.

What this buys: tamper *evidence* (a changed file or a broken chain is caught),
not tamper *proof* — anyone who can rewrite the whole folder can rewrite the
chain too. Anchor the head somewhere else (a commit, a timestamp, a remote log)
if you need more.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path


def canonical(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: str | Path) -> str:
    return sha_bytes(Path(path).read_bytes())


def spec_hash(spec: dict) -> str:
    """Fingerprint of the measurement definition (judge, anchor, seed, prompt set...)."""
    return sha_bytes(canonical(spec))


def record_run(root: str | Path, run_id: str, spec: dict, *, inputs: list[str],
               outputs: list[str], counts: dict | None = None,
               status: str = "success", exit_code: int = 0, argv: list[str] | None = None,
               ts: str | None = None) -> dict:
    """Write runs/<run_id>/manifest.json, append to the chain, move runs/HEAD."""
    root = Path(root)
    runs = root / "runs"
    (runs / run_id).mkdir(parents=True, exist_ok=True)

    manifest = {
        "run_id": run_id,
        "ts": ts or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "argv": argv or sys.argv,
        "spec": spec,
        "spec_hash": spec_hash(spec),
        "inputs": [{"path": p, "sha256": sha_file(root / p)} for p in inputs],
        "outputs": [{"path": p, "sha256": sha_file(root / p)} for p in outputs],
        "counts": counts or {},
        "status": status,
        "exit_code": exit_code,
    }
    (runs / run_id / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")

    index = runs / "index.jsonl"
    prev = ""
    n = 0
    if index.exists():
        lines = [l for l in index.read_text(encoding="utf-8").splitlines() if l.strip()]
        n = len(lines)
        if lines:
            prev = sha_bytes(canonical(json.loads(lines[-1])))
    rec = {"seq": n + 1, "run": run_id,
           "manifest_sha256": sha_bytes(canonical(manifest)), "prev": prev}
    with index.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True,
                            separators=(",", ":")) + "\n")
    (runs / "HEAD").write_text(sha_bytes(canonical(rec)) + "\n", encoding="utf-8")
    return manifest


def read_index(runs: str | Path = "runs") -> list[dict]:
    p = Path(runs) / "index.jsonl"
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def verify_chain(runs: str | Path = "runs") -> list[str]:
    """Return a list of problems: broken link, bad head, missing manifest."""
    runs = Path(runs)
    problems: list[str] = []
    recs = read_index(runs)
    if not recs:
        return [f"no index records under {runs}"]
    prev = ""
    for i, rec in enumerate(recs):
        if rec.get("prev", "") != prev:
            problems.append(f"chain broken at seq {rec.get('seq', i + 1)}: prev does not match")
        prev = sha_bytes(canonical(rec))
        mpath = runs / str(rec.get("run")) / "manifest.json"
        if not mpath.exists():
            problems.append(f"missing manifest for run {rec.get('run')}")
        else:
            m = json.loads(mpath.read_text(encoding="utf-8"))
            if sha_bytes(canonical(m)) != rec.get("manifest_sha256"):
                problems.append(f"manifest changed after it was recorded: {rec.get('run')}")
    head = runs / "HEAD"
    if not head.exists():
        problems.append("runs/HEAD is missing")
    elif head.read_text(encoding="utf-8").strip() != prev:
        problems.append("runs/HEAD does not match the last index record")
    return problems
