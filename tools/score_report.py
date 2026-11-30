# -*- coding: utf-8 -*-
"""Same numbers as summary.md, but always printed as a plain-text evidence block.

    python tools/score_report.py            # human readable + JSON
    python tools/score_report.py --json     # JSON only

Nothing here is handwritten: every value comes from report.compute_from_csv().
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "evals", "ops", "event_plan")
sys.path.insert(0, HERE)

import report  # noqa: E402
import rubric  # noqa: E402


def snapshot():
    agg = report.compute_from_csv(BASE)
    return {
        "samples": agg["sample_count"],
        "raters": agg["rater_count"],
        "dim_means": {k: round(v, 3) for k, v in agg["dim_means"].items()},
        "overall_mean": round(agg["overall_mean"], 3),
        "veto_count": agg["veto_count"],
        "veto_items_by_sample": agg["veto_hits"],
        "gap_pass": agg["gap_pass"],
        "gap_total": agg["gap_total"],
        "gap_ratio": round(agg["gap_ratio"], 4),
        "gate": agg["gate"],
        "thresholds": agg["thresholds"],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="print the recomputed score snapshot")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    snap = snapshot()
    if args.json:
        print(json.dumps(snap, ensure_ascii=False, indent=2))
        return 0
    print("samples=%d raters=%d cells=%d" % (snap["samples"], snap["raters"], snap["gap_total"]))
    for code in rubric.DIM_CODES:
        print("mean.%-14s %.3f (gate >= %.1f: %s)" % (
            code, snap["dim_means"][code], snap["thresholds"]["avg_min"],
            "ok" if snap["dim_means"][code] >= snap["thresholds"]["avg_min"] else "below"))
    print("mean.overall      %.3f" % snap["overall_mean"])
    print("veto_count        %d (max %d)" % (snap["veto_count"], snap["thresholds"]["veto_max"]))
    print("gap_ratio         %d/%d = %.2f%%" % (
        snap["gap_pass"], snap["gap_total"], snap["gap_ratio"] * 100))
    print("gate              %s" % snap["gate"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
