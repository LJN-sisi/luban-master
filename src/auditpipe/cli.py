# -*- coding: utf-8 -*-
"""Command line entry point: `auditpipe [options] <command>`."""
from __future__ import annotations

import argparse
import json
import sys

from . import core, drill
from .config import load


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="auditpipe",
        description="Check a paper's claims against its own numbers, tables, figures and builds.",
    )
    ap.add_argument("-c", "--config", default="audit.toml", help="path to audit.toml")
    ap.add_argument("--version", action="version", version="luban-master 0.1.0")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check", help="run the checks against the current build")
    sub.add_parser("coldstart", help="rebuild in a clean copy and run the checks")
    sub.add_parser("stability", help="run coldstart three times and compare artifact hashes")
    sub.add_parser("freshness", help="compare artifacts with the stability record")
    fz = sub.add_parser("freeze", help="record the deliverable hashes")
    fz.add_argument("--verify", action="store_true", help="verify against the freeze record")
    fz.add_argument("--note", default="", help="free-form note stored with the record")
    rp = sub.add_parser("report", help="write the Audit Passport (REPORT.html, REPORT.md, report.json)")
    rp.add_argument("--out", default=None, help="output directory (default: reports/)")
    sub.add_parser("drill", help="break a copy on purpose and assert that a check catches it")

    args = ap.parse_args(argv)
    cfg = load(args.config)

    if args.cmd == "check":
        res = core.run_checks(cfg)
        print(core.render(res))
        return 0 if core.all_ok(res) else 1

    if args.cmd == "coldstart":
        out = core.coldstart(cfg)
        print("build rc:", out["rc"])
        print(core.render(out["results"]))
        return 0 if (out["rc"] == 0 and core.all_ok(out["results"])) else 1

    if args.cmd == "stability":
        rec = core.stability(cfg)
        print(json.dumps(rec, ensure_ascii=False, indent=1))
        return 0 if (rec["identical"] and rec["clean"]) else 1

    if args.cmd == "freshness":
        fr = core.freshness(cfg)
        for f in fr:
            print(f"- {f.message}")
        print("freshness:", "PASS" if not fr else "FAIL")
        return 0 if not fr else 1

    if args.cmd == "freeze":
        if args.verify:
            fz = core.freeze_verify(cfg)
            for f in fz:
                print(f"- {f.message}")
            print("freeze:", "PASS" if not fz else "FAIL")
            return 0 if not fz else 1
        rec = core.freeze(cfg, args.note)
        print(json.dumps(rec, ensure_ascii=False, indent=1))
        return 0

    if args.cmd == "report":
        from . import report as _rep
        out = _rep.write_report(cfg, args.out)
        print("%s | report sha256 %s" % (out["verdict"].upper(), out["sha"][:16]))
        print("wrote", out["dir"], "(REPORT.html, REPORT.md, report.json)")
        return 0 if out["verdict"] == "pass" else 1

    if args.cmd == "drill":
        res = drill.run(cfg)
        bad = [r for r in res if not r["caught"]]
        for r in res:
            mark = "ok" if r["caught"] else "MISS"
            print(f"[{mark}] drill {r['name']}: expected `{r['expect']}` to fire")
        print(f"drills caught: {len(res) - len(bad)} / {len(res)}")
        return 0 if not bad else 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
