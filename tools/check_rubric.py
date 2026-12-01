# -*- coding: utf-8 -*-
"""Assert the rubric is complete (AC2) and the summary matches the CSVs (AC3).

    python tools/check_rubric.py --rubric     # AC2 assertions on rubric.md
    python tools/check_rubric.py --summary    # AC3 assertions on summary.md vs CSVs
    python tools/check_rubric.py --all --json

Exit codes: 0 pass, 1 assertion failed, 2 data error.
"""
import argparse
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "evals", "ops", "event_plan")
sys.path.insert(0, HERE)

import report  # noqa: E402
import rubric  # noqa: E402


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def split_dimension_blocks(text):
    """Return {dim_code: block_text} for the five rubric dimensions."""
    blocks = {}
    parts = re.split(r"\n### 维度 \d+：", text)
    for part in parts[1:]:
        for dim in rubric.DIMENSIONS:
            if ("（%s）" % dim["code"]) in part.split("\n")[0]:
                blocks[dim["code"]] = part
    return blocks


def check_rubric(base=BASE):
    text = read(os.path.join(base, "rubric.md"))
    results = []

    def add(name, ok, detail):
        results.append({"check": name, "ok": bool(ok), "detail": detail})

    blocks = split_dimension_blocks(text)
    add("ac2.dimension_count", len(blocks) == 5, "dimensions found: %s" % sorted(blocks))

    total_blocks = 0
    per_dim_scores = {}
    for code in rubric.DIM_CODES:
        block = blocks.get(code, "")
        scores = [int(m) for m in re.findall(r"#### ([1-5]) 分", block)]
        per_dim_scores[code] = scores
        total_blocks += len(scores)
    add("ac2.score_blocks_total", total_blocks >= 25,
        "dimension x score example blocks = %d (expect >= 25)" % total_blocks)
    add("ac2.every_dimension_full", all(sorted(v) == [1, 2, 3, 4, 5] for v in per_dim_scores.values()),
        "per-dimension blocks: %s" % per_dim_scores)

    missing = []
    for code in rubric.DIM_CODES:
        block = blocks.get(code, "")
        for score in (1, 2, 3, 4, 5):
            seg = re.search(r"#### %d 分(.*?)(?=\n#### |\Z)" % score, block, re.S)
            if not seg:
                missing.append("%s.%d missing" % (code, score))
                continue
            body = seg.group(1)
            if "判定要点：" not in body:
                missing.append("%s.%d no criterion" % (code, score))
            if "示例：" not in body:
                missing.append("%s.%d no example" % (code, score))
            if "判定理由：" not in body:
                missing.append("%s.%d no reason" % (code, score))
    add("ac2.block_triplet", not missing, "incomplete blocks: %s" % missing)

    anchor_missing = []
    for code in rubric.DIM_CODES:
        block = blocks.get(code, "")
        for score in (2, 4):
            seg = re.search(r"#### %d 分(.*?)(?=\n#### |\Z)" % score, block, re.S)
            if not seg or "锚定：" not in seg.group(1):
                anchor_missing.append("%s.%d" % (code, score))
    add("ac2.anchor_2_4", not anchor_missing, "2/4 anchors missing: %s" % anchor_missing)

    veto_missing = [v["name"] for v in rubric.VETO_ITEMS if v["name"] not in text]
    add("ac2.veto_items", not veto_missing, "veto names missing verbatim: %s" % veto_missing)
    add("ac2.veto_count", text.count("### 否决 ") == 4,
        "veto sections = %d (expect 4)" % text.count("### 否决 "))

    tpl = os.path.join(base, "scores-template.csv")
    with open(tpl, encoding="utf-8-sig", newline="") as fh:
        header = next(csv.reader(fh))
    need = list(rubric.DIM_CODES) + ["veto_" + c for c in rubric.VETO_CODES] + ["sample_id", "rater"]
    lacking = [col for col in need if col not in header]
    add("ac2.csv_header", not lacking, "template header missing: %s (header=%s)" % (lacking, header))

    add("ac2.avg_gate_documented", ("%.1f" % rubric.GATE_AVG_MIN) in text,
        "gate average documented: >= %.1f" % rubric.GATE_AVG_MIN)
    add("ac2.example_shared_source", rubric.REFERENCE_FRAGMENT in text,
        "all examples anchored to %s" % rubric.REFERENCE_FRAGMENT)
    add("ac2.reference_fragment_in_samples",
        os.path.exists(os.path.join(base, "inputs", "salon-1.json")),
        "inputs/salon-1.json exists")
    return results


def check_summary(base=BASE):
    results = []

    def add(name, ok, detail):
        results.append({"check": name, "ok": bool(ok), "detail": detail})

    text = read(os.path.join(base, "summary.md"))
    agg = report.compute_from_csv(base)
    source = report.detect_score_source(base)
    demo = source == report.DEMO_SOURCE
    # 演示分数不是实测一致率，证据行必须写明来源；AI 评审分数同样要写明是复算值。
    tag = "（构造演示值）" if demo else "（AI 评审员复算值）" if source == report.AI_REVIEW_SOURCE else ""

    for code in rubric.DIM_CODES:
        value = "%.3f" % agg["dim_means"][code]
        add("ac3.mean.%s" % code, value in text, "dim mean %s = %s present%s" % (code, value, tag))

    add("ac3.veto_count", ("否决次数：**%d**" % agg["veto_count"]) in text,
        "veto count %d present%s" % (agg["veto_count"], tag))
    add("ac3.gap_denominator", ("/ %d" % agg["gap_total"]) in text and agg["gap_total"] == 50,
        "gap denominator = %d (expect 50 = 10 samples x 5 dimensions)" % agg["gap_total"])
    add("ac3.gap_ratio", ("%.2f%%" % (agg["gap_ratio"] * 100)) in text,
        "gap ratio %.2f%% present%s" % (agg["gap_ratio"] * 100, tag))
    add("ac3.gate_line", ("- 结论：**%s**" % agg["gate"]) in text, "gate line %s present%s" % (agg["gate"], tag))
    add("ac3.threshold_text", ("各维度均分不低于 %.1f 且一票否决为 %d" % (
        rubric.GATE_AVG_MIN, rubric.GATE_VETO_MAX)) in text, "threshold sentence present")
    add("ac3.per_sample_rows", all(sid in text for sid in [r["sample_id"] for r in agg["per_sample"]]),
        "all 10 sample ids listed")

    # 分数来源必须与报告的措辞一致：
    # DEMO 要说成构造演示值并写明尚未完成；AI_REVIEW 要说成两个独立 AI 评审员、非人类评分人；
    # HUMAN 的口径段不得带 DEMO / AI_REVIEW 标记。
    if source == report.DEMO_SOURCE:
        missing_demo = [kw for kw in ("构造演示值", "尚未完成", "如何补做真实双人评分", "DEMO")
                        if kw not in text]
        add("ac3.demo_disclosure", not missing_demo,
            "DEMO scores: summary.md discloses 构造演示值 / 尚未完成 / 补做步骤 (missing=%s)"
            % missing_demo)
    elif source == report.AI_REVIEW_SOURCE:
        missing_ai = [kw for kw in ("两个独立 AI 评审员", "不是人类评分人", "AI_REVIEW", "如何换成人类评分人")
                      if kw not in text]
        add("ac3.demo_disclosure", not missing_ai,
            "AI_REVIEW scores: summary.md discloses 两个独立 AI 评审员 / 非人类评分人 / 换人类步骤 (missing=%s)"
            % missing_ai)
    else:
        add("ac3.demo_disclosure",
            "DEMO" not in text.split("## 8.")[0] and "AI_REVIEW" not in text.split("## 8.")[0],
            "human scores: summary.md 口径段 carries no DEMO / AI_REVIEW marker")
    return results


def check_partial_scores(base=BASE):
    """A missing rater must raise, never silently skip a sample (AC3 boundary)."""
    import tempfile
    import shutil
    tmp = tempfile.mkdtemp(prefix="scorecheck-")
    try:
        os.makedirs(os.path.join(tmp, "scores"))
        for rater in ("rater1", "rater2"):
            shutil.copy(os.path.join(base, "scores", rater + ".csv"),
                        os.path.join(tmp, "scores", rater + ".csv"))
        path = os.path.join(tmp, "scores", "rater2.csv")
        with open(path, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.reader(fh))
        with open(path, "w", encoding="utf-8", newline="") as fh:
            csv.writer(fh).writerows([r for r in rows if r[0] != "salon-2"])
        try:
            report.compute_from_csv(tmp)
            return False, "missing rater row was silently skipped"
        except report.ScoreError as exc:
            return True, "raised ScoreError: %s" % exc
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="rubric and summary assertions")
    ap.add_argument("--rubric", action="store_true")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--base", default=BASE)
    args = ap.parse_args(argv)
    if not (args.rubric or args.summary or args.all):
        ap.print_help()
        return 2
    results = []
    if args.rubric or args.all:
        results.extend(check_rubric(args.base))
    if args.summary or args.all:
        results.extend(check_summary(args.base))
        ok, detail = check_partial_scores(args.base)
        results.append({"check": "ac3.missing_rater_raises", "ok": ok, "detail": detail})
    failed = [r for r in results if not r["ok"]]
    if args.json:
        print(json.dumps({"checks": results, "failed": len(failed)}, ensure_ascii=False, indent=2))
    else:
        for r in results:
            print("%s %-34s %s" % ("PASS" if r["ok"] else "FAIL", r["check"], r["detail"]))
        print("checks: %d, failed: %d" % (len(results), len(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
