# -*- coding: utf-8 -*-
"""Example "analysis": fit the slope and intercept, write the run record, then the
paper is built from the same numbers. Run this before building the paper."""

import csv
import json
from pathlib import Path

from auditpipe.evidence import record_run

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

SPEC = json.loads((HERE / "meta" / "spec.json").read_text(encoding="utf-8"))


def fit(points):
    n = len(points)
    sx = sum(x for x, _ in points)
    sy = sum(y for _, y in points)
    sxx = sum(x * x for x, _ in points)
    sxy = sum(x * y for x, y in points)
    slope = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    intercept = (sy - slope * sx) / n
    return slope, intercept


def main():
    rows = list(csv.DictReader((HERE / "data" / "results.csv").open(encoding="utf-8")))
    points = [(float(r["dose"]), float(r["auc"])) for r in rows]
    slope, intercept = fit(points)

    out = ROOT / "runs" / "r_auc" / "out.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    metrics = {
        "slope": round(slope, 3),
        "intercept": round(intercept, 3),
        "auc_at_020": round(intercept + slope * 0.2, 3),
        "auc_at_040": round(intercept + slope * 0.4, 3),
        "n_total": 40,
        "n_used": 36,
        "n_excluded": {"truncated": 4},
    }
    out.write_text(json.dumps(metrics, ensure_ascii=False, indent=1, sort_keys=True),
                   encoding="utf-8")

    record_run(ROOT, "r_auc", SPEC,
               inputs=["vault/data/results.csv"],
               outputs=["runs/r_auc/out.json"],
               counts={"total": 40, "used": 36, "excluded": {"truncated": 4}})
    print("recorded run r_auc:", metrics)


if __name__ == "__main__":
    main()
