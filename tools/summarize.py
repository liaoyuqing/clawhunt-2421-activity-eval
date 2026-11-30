# -*- coding: utf-8 -*-
"""Render evals/ops/event_plan/summary.md from the two rater CSVs (AC3).

usage: python tools/summarize.py [--out evals/ops/event_plan/summary.md]
Every number below comes from report.compute_from_csv; nothing is typed by hand.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "evals", "ops", "event_plan")
sys.path.insert(0, HERE)

import report  # noqa: E402
import rubric  # noqa: E402


def fmt(value):
    return "%.3f" % value


def render(agg):
    t = agg["thresholds"]
    out = []
    out.append("# 评测汇总报告（S5-OPS-014 活动方案评测集）")
    out.append("")
    out.append("> 本文件由 `python tools/summarize.py` 从 `scores/rater1.csv`、`scores/rater2.csv` 复算生成，所有数字均由脚本计算，未手工填写。")
    out.append("")
    out.append("## 1. 口径")
    out.append("")
    out.append("- 样本数 %d，评分人 %d 名（rater1、rater2 独立打分，互不可见）。" % (agg["sample_count"], agg["rater_count"]))
    out.append("- 维度数 %d，维度-评分单元总数 %d。" % (len(rubric.DIM_CODES), agg["gap_total"]))
    out.append("- 均分 = 该维度全部维度-评分单元的算术平均。")
    out.append("- 两人分差 = |rater1 - rater2|，逐维逐份计算；分差 ≤ %d 记为一致。" % t["gap_max"])
    out.append("- 分差比例的分母 = 维度 × 样本数 × 1（两个人两列合起来算一个单元）= %d 个维度-样本单元。" % agg["gap_total"])
    out.append("- 一票否决按「任一评分人标记任一否决项」计为整份否决，与维度分独立。")
    out.append("")
    out.append("## 2. 各维度均分")
    out.append("")
    out.append("| 维度 | 维度名 | 均分 | 门槛 ≥%.1f | 判定 |" % t["avg_min"])
    out.append("| --- | --- | --- | --- | --- |")
    for code in rubric.DIM_CODES:
        mean = agg["dim_means"][code]
        out.append("| %s | %s | %s | %s | %s |" % (
            code, rubric.DIM_NAMES[code], fmt(mean), "%.1f" % t["avg_min"],
            "达标" if mean >= t["avg_min"] else "未达标"))
    out.append("| **总体** | 五维合计 | **%s** | %.1f | %s |" % (
        fmt(agg["overall_mean"]), t["avg_min"], "达标" if agg["overall_mean"] >= t["avg_min"] else "未达标"))
    out.append("")
    out.append("## 3. 一票否决")
    out.append("")
    out.append("否决次数：**%d**（门槛 ≤ %d）。" % (agg["veto_count"], t["veto_max"]))
    if agg["veto_hits"]:
        out.append("")
        out.append("| 样本 | 触发否决项 |")
        out.append("| --- | --- |")
        for hit in agg["veto_hits"]:
            out.append("| %s | %s |" % (hit["sample_id"], "、".join(hit["items"])))
    else:
        out.append("")
        out.append("10 份样本均未触发任一否决项（价格或金额计算 / 编造嘉宾 / 风险预案少于 3 条 / 越权表述）。")
    out.append("")
    out.append("## 4. 两人分差不超过 1 分的比例")
    out.append("")
    out.append("- 一致单元数：%d / %d" % (agg["gap_pass"], agg["gap_total"]))
    out.append("- 比例：**%s**（= %d / %d，分母为维度-样本单元数 %d）" % (
        "%.2f%%" % (agg["gap_ratio"] * 100), agg["gap_pass"], agg["gap_total"], agg["gap_total"]))
    out.append("")
    out.append("## 5. 门槛判定")
    out.append("")
    out.append("门槛原文：各维度均分不低于 %.1f 且一票否决为 %d。" % (t["avg_min"], t["veto_max"]))
    out.append("")
    out.append("- 维度均分全部 ≥%.1f：%s" % (t["avg_min"], "是" if agg["gate_avg_ok"] else "否"))
    out.append("- 一票否决次数 = %d：%s" % (agg["veto_count"], "是" if agg["gate_veto_ok"] else "否"))
    out.append("- 结论：**%s**" % agg["gate"])
    out.append("")
    out.append("## 6. 逐份明细")
    out.append("")
    head = "| 样本 | " + " | ".join(rubric.DIM_CODES) + " | 分差 | 否决 |"
    out.append(head)
    out.append("| --- |" + " --- |" * (len(rubric.DIM_CODES) + 2))
    for row in agg["per_sample"]:
        cells = []
        for code in rubric.DIM_CODES:
            cells.append("%d/%d" % (row["scores"]["rater1"][code], row["scores"]["rater2"][code]))
        gap = "/".join(str(row["gaps"][c]) for c in rubric.DIM_CODES)
        out.append("| %s | %s | %s | %s |" % (
            row["sample_id"], " | ".join(cells), gap,
            "是" if row["vetoed"] else "否"))
    out.append("")
    out.append("单元格格式为 rater1/rater2；分差列按维度顺序列出 |rater1-rater2|。")
    out.append("")
    out.append("## 7. 复算命令")
    out.append("")
    out.append("```")
    out.append("python tools/summarize.py            # 重新生成本文件")
    out.append("python tools/summarize.py --check     # 只校验现有 summary.md 与 CSV 是否一致")
    out.append("```")
    out.append("")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="render summary.md from rater CSVs")
    ap.add_argument("--out", default=os.path.join(BASE, "summary.md"))
    ap.add_argument("--check", action="store_true", help="compare existing file instead of writing")
    args = ap.parse_args(argv)
    try:
        agg = report.compute_from_csv()
    except report.ScoreError as exc:
        print("SCORE_ERROR: %s" % exc)
        return 2
    text = render(agg)
    if args.check:
        with open(args.out, encoding="utf-8") as fh:
            current = fh.read()
        if current != text:
            print("SUMMARY_MISMATCH: %s differs from CSV recomputation" % args.out)
            return 3
        print("SUMMARY_OK: %s matches CSV recomputation" % args.out)
        return 0
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("SUMMARY_WRITTEN: %s" % args.out)
    print("DIM_MEANS: " + ", ".join("%s=%s" % (c, fmt(agg["dim_means"][c])) for c in rubric.DIM_CODES))
    print("OVERALL_MEAN: %s" % fmt(agg["overall_mean"]))
    print("VETO_COUNT: %d" % agg["veto_count"])
    print("GAP_RATIO: %d/%d" % (agg["gap_pass"], agg["gap_total"]))
    print("GATE: %s" % agg["gate"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
