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
        "score_source": report.detect_score_source(BASE),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="print the recomputed score snapshot")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    snap = snapshot()
    demo = snap["score_source"] == report.DEMO_SOURCE
    ai_review = snap["score_source"] == report.AI_REVIEW_SOURCE
    # 演示分数或 AI 评审分数下，每一个数字都带上来源标记，避免被单独摘出来当成人类评分人的实测结果。
    tag = "  [构造演示值]" if demo else "  [AI 评审员复算值]" if ai_review else ""
    if args.json:
        print(json.dumps(snap, ensure_ascii=False, indent=2))
        return 0
    print("samples=%d raters=%d cells=%d%s" % (snap["samples"], snap["raters"], snap["gap_total"], tag))
    for code in rubric.DIM_CODES:
        print("mean.%-14s %.3f (gate >= %.1f: %s)%s" % (
            code, snap["dim_means"][code], snap["thresholds"]["avg_min"],
            "ok" if snap["dim_means"][code] >= snap["thresholds"]["avg_min"] else "below", tag))
    print("mean.overall      %.3f%s" % (snap["overall_mean"], tag))
    print("veto_count        %d (max %d)%s" % (snap["veto_count"], snap["thresholds"]["veto_max"], tag))
    print("gap_ratio         %d/%d = %.2f%%%s" % (
        snap["gap_pass"], snap["gap_total"], snap["gap_ratio"] * 100, tag))
    print("gate              %s%s" % (snap["gate"], tag))
    if demo:
        print("score_source      DEMO (构造演示值，非两名独立评分人的实测打分)")
    elif ai_review:
        print("score_source      AI_REVIEW (两个独立 AI 评审员背对背打分的复算值，非人类评分人)")
    else:
        print("score_source      HUMAN (scores/*.csv 已由两名人类评分人填写，无 DEMO / AI_REVIEW 标记)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
