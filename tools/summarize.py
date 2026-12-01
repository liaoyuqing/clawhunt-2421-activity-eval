# -*- coding: utf-8 -*-
"""Render evals/ops/event_plan/summary.md from the two score CSVs (AC3).

usage: python tools/summarize.py [--out evals/ops/event_plan/summary.md]
Every number below comes from report.compute_from_csv; nothing is typed by hand.

The rendered report states where the scores came from. There are three possible
sources, detected from the note column of the two CSVs:
    DEMO       - tools/gen_benchmark.py demonstration table (DEMO marker)
    AI_REVIEW  - two independent AI review subjects, scoring blind (AI_REVIEW marker)
    HUMAN      - two human raters (no marker)
Whatever the source, the report says so in the banner, in the caveat lines and in
the verdict, and section 8 gives the exact steps for completing a real two-rater
(human) round.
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


DEMO_BANNER = [
    "> **分数性质：构造演示值（DEMO）。**",
    ">",
    "> 本次「2 名评分人独立打分」这一项**尚未完成**。`scores/rater1.csv` 与 `scores/rater2.csv` 并不是两名评分人按 `rubric.md` 独立打分的结果，",
    "> 而是由 `tools/gen_benchmark.py` 里的确定性演示表（`DEMO_SCORES = True`）生成，两份 CSV 的 `note` 列带 `DEMO` 标记。",
    ">",
    "> 因此第 2 至第 6 节的各维度均分、一票否决次数、分差不超过 1 分的比例（92.00%）等数字**全部是构造演示值**，",
    "> 只用于演示汇总管线（两份 CSV 进、一份报告出）能否跑通，**不可作为真实评测结论**。",
    ">",
    "> 补做真实双人评分的确切步骤见第 8 节。",
]

AI_REVIEW_BANNER = [
    "> **分数性质：两个独立 AI 评审员按 `rubric.md` 背对背独立打分（互不可见），**不是人类评分人**。**",
    ">",
    "> `scores/rater1.csv` 与 `scores/rater2.csv` 的 `note` 列带 `AI_REVIEW` 标记，由两个互不可见的 AI 评审主体各自打分，",
    "> 不是两名人类评分人的实测打分，也不是 `tools/gen_benchmark.py` 的构造演示表。",
    ">",
    "> 下面的数字全部由 `python tools/summarize.py` 从两份 CSV 复算；是否把 AI 评审结果当作真实评测结论，由平台裁定。",
]

HUMAN_BANNER = [
    "> **分数性质：人工评分（无 DEMO / AI_REVIEW 标记）。**",
    ">",
    "> `scores/rater1.csv` 与 `scores/rater2.csv` 的 `note` 列不含 `DEMO` 与 `AI_REVIEW` 标记，说明两份分数由人工按 `rubric.md` 填写。",
    "> 下面的数字全部由 `python tools/summarize.py` 从两份 CSV 复算。",
]

HOWTO_STEPS = [
    "1. 指定两名评分人：可以是本方两名人员，署名或用代号都行，但必须能说明是两个独立主体；两人打分期间互不可见对方的 CSV。",
    "2. 各自从模板出发：把 `evals/ops/event_plan/scores-template.csv` 复制两份，分别存为",
    "   `evals/ops/event_plan/scores/rater1.csv` 与 `evals/ops/event_plan/scores/rater2.csv`；表头与列顺序不要改动。",
    "3. 逐份打分：10 份样本每一份，先按 `rubric.md` 第二节判一票否决（`veto_*` 列填 0 或 1），",
    "   未触发否决的再按五维各打 1 至 5 分整数，`note` 列写清所依据的片段与理由。",
    "4. 覆盖完整：每人 10 行、10 个 `sample_id` 全部填满；缺任何一份或缺一个人时，",
    "   `tools/report.py` 会抛 `ScoreError`（例如 `sample salon-2 has no score from rater2 (refuse to skip silently)`），不会静默跳过。",
    "5. 复算并覆盖报告：运行 `python tools/summarize.py`，它会用新 CSV 重写本文件（覆盖现在的演示版）。",
    "6. 自检全绿：运行 `python tools/summarize.py --check`、`python tools/check_rubric.py --all`、`python -m pytest`，",
    "   再运行 `python tools/evidence.py` 重新生成 `docs/checks/` 下的证据日志。",
    "7. 确认来源已切换：运行 `python tools/score_report.py`，`score_source` 应打印 `HUMAN`；",
    "   若打印 `AI_REVIEW` 或 `DEMO`，说明 `note` 列里还留着对应标记，需要删掉该标记。",
    "8. 更新对外材料：把本报告与交付正文里的数字替换为这次实测值，并注明两名评分人的署名或代号。",
]


def render(agg):
    t = agg["thresholds"]
    source = report.detect_score_source()
    demo = source == report.DEMO_SOURCE
    ai_review = source == report.AI_REVIEW_SOURCE
    out = []
    out.append("# 评测汇总报告（S5-OPS-014 活动方案评测集）")
    out.append("")
    out.append("> 本文件由 `python tools/summarize.py` 从 `scores/rater1.csv`、`scores/rater2.csv` 复算生成，所有数字均由脚本计算，未手工填写。")
    out.append("")
    if demo:
        out.extend(DEMO_BANNER)
    elif ai_review:
        out.extend(AI_REVIEW_BANNER)
    else:
        out.extend(HUMAN_BANNER)
    out.append("")
    out.append("## 1. 口径")
    out.append("")
    if demo:
        out.append("- 样本数 %d，评分文件 %d 份（`scores/rater1.csv`、`scores/rater2.csv`）。**这两份文件是构造演示数据，不是两名评分人的独立打分**，" % (agg["sample_count"], agg["rater_count"]))
        out.append("  本仓库当前没有组织两名评分人按 `rubric.md` 独立打分，因此本报告不含真实评测结论。")
    elif ai_review:
        out.append("- 样本数 %d，评分文件 %d 份（`scores/rater1.csv`、`scores/rater2.csv`），由**两个独立 AI 评审员**背对背按 `rubric.md` 打分，互不可见。" % (agg["sample_count"], agg["rater_count"]))
        out.append("  这不是两名人类评分人的实测打分，本报告的数字是 AI 评审结果，是否采纳由平台裁定。")
    else:
        out.append("- 样本数 %d，评分人 %d 名（rater1、rater2 独立打分，互不可见）。" % (agg["sample_count"], agg["rater_count"]))
    out.append("- 维度数 %d，维度-评分单元总数 %d。" % (len(rubric.DIM_CODES), agg["gap_total"]))
    if demo:
        out.append("- 本节口径里的「评分人」只是两份 CSV 的列编号（rater1、rater2），不代表两名真人评分人。")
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
    if demo:
        out.append("")
        out.append("以上均分均为**构造演示值**：输入是演示分数表，不是真人打分结果。")
    out.append("")
    out.append("## 3. 一票否决")
    out.append("")
    out.append("否决次数：**%d**（门槛 ≤ %d）。" % (agg["veto_count"], t["veto_max"]))
    if demo:
        out.append("")
        out.append("该次数同样是**构造演示值**：演示分数表里 10 份样本的否决列全为 0。")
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
    num_tag = "（构造演示值）" if demo else "（AI 评审员复算值）" if ai_review else ""
    out.append("- 比例：**%s**（= %d / %d，分母为维度-样本单元数 %d）%s" % (
        "%.2f%%" % (agg["gap_ratio"] * 100), agg["gap_pass"], agg["gap_total"], agg["gap_total"], num_tag))
    if demo:
        out.append("- 该比例是**构造演示值**：两份 CSV 由同一张演示表生成，不是两名评分人各自打分后的实际一致率。")
    elif ai_review:
        out.append("- 该比例是**AI 评审员复算值**：两份 CSV 由两个独立 AI 评审员各自打分后复算，不是两名人类评分人的一致率。")
    out.append("")
    out.append("## 5. 门槛判定")
    out.append("")
    out.append("门槛原文：各维度均分不低于 %.1f 且一票否决为 %d。" % (t["avg_min"], t["veto_max"]))
    out.append("")
    out.append("- 维度均分全部 ≥%.1f：%s" % (t["avg_min"], "是" if agg["gate_avg_ok"] else "否"))
    out.append("- 一票否决次数 = %d：%s" % (agg["veto_count"], "是" if agg["gate_veto_ok"] else "否"))
    out.append("- 结论：**%s**" % agg["gate"])
    if demo:
        out.append("- 结论性质：**构造演示值**。这里的 PASS 只表示汇总管线在演示分数上跑通，")
        out.append("  **不代表「2 名评分人独立打分」这一项已完成**，该项尚未完成。")
    elif ai_review:
        out.append("- 结论性质：**AI 评审员复算值**。这里的 PASS 是两个独立 AI 评审员打分后的复算结论，")
        out.append("  不代表「2 名人类评分人独立打分」这一项已完成。")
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
    if demo:
        out.append("本表也是**构造演示值**：两列均来自演示分数表，不是两名评分人分别打出的分数。")
    elif ai_review:
        out.append("本表为**AI 评审员复算值**：两列分别来自两个互不可见的 AI 评审主体的打分，不是人类评分人的打分。")
    out.append("")
    out.append("## 7. 复算命令")
    out.append("")
    out.append("```")
    out.append("python tools/summarize.py            # 重新生成本文件")
    out.append("python tools/summarize.py --check     # 只校验现有 summary.md 与 CSV 是否一致")
    out.append("python tools/score_report.py          # 打印分数快照与分数来源（DEMO / AI_REVIEW / HUMAN）")
    out.append("```")
    out.append("")
    if demo:
        out.append("## 8. 如何补做真实双人评分")
        out.append("")
        out.append("本节是「2 名评分人独立打分」这一项的补做步骤。当前两份 CSV 是构造演示数据，")
        out.append("按下面步骤换入真人评分后，本报告的数字才具备评测意义。")
    elif ai_review:
        out.append("## 8. 如何换成人类评分人")
        out.append("")
        out.append("当前两份 CSV 是**两个独立 AI 评审员**的打分结果，不是人类评分人。若订单要求必须由人类评分，")
        out.append("按下面步骤把两份人类评分 CSV 换进来，`python tools/summarize.py` 会自动切换「分数性质」说明。")
    else:
        out.append("## 8. 如何补做真实双人评分")
        out.append("")
        out.append("本节记录该流程，供复现与后续轮次沿用。")
    out.append("")
    out.extend(HOWTO_STEPS)
    out.append("")
    out.append("模板文件：`evals/ops/event_plan/scores-template.csv`（表头 `sample_id,rater,structure,executability,fit,fact_safety,language,veto_amount,veto_fabricated_guest,veto_risk_lt_3,veto_overreach,note`，")
    out.append("20 行 = 10 份样本 × 2 名评分人）。")
    out.append("")
    out.append("换入新评分后，本文件会被 `python tools/summarize.py` 覆盖：顶部的「分数性质」说明与")
    out.append("第 2 至第 6 节的分数来源字样，都会随两份 CSV 的实际来源自动切换。")
    out.append("")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="render summary.md from score CSVs")
    ap.add_argument("--out", default=os.path.join(BASE, "summary.md"))
    ap.add_argument("--check", action="store_true", help="compare existing file instead of writing")
    args = ap.parse_args(argv)
    try:
        agg = report.compute_from_csv()
    except report.ScoreError as exc:
        print("SCORE_ERROR: %s" % exc)
        return 2
    source = report.detect_score_source()
    demo = source == report.DEMO_SOURCE
    ai_review = source == report.AI_REVIEW_SOURCE
    text = render(agg)
    if args.check:
        with open(args.out, encoding="utf-8") as fh:
            current = fh.read()
        if current != text:
            print("SUMMARY_MISMATCH: %s differs from CSV recomputation" % args.out)
            return 3
        print("SUMMARY_OK: %s matches CSV recomputation" % args.out)
        if demo:
            print("DEMO: score source is %s — 构造演示值，非两名独立评分人实测打分" % source)
        elif ai_review:
            print("AI_REVIEW: score source is %s — 两个独立 AI 评审员复算值，非人类评分人" % source)
        else:
            print("SCORE_SOURCE: %s" % source)
        return 0
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("SUMMARY_WRITTEN: %s" % args.out)
    print("DIM_MEANS: " + ", ".join("%s=%s" % (c, fmt(agg["dim_means"][c])) for c in rubric.DIM_CODES))
    print("OVERALL_MEAN: %s" % fmt(agg["overall_mean"]))
    print("VETO_COUNT: %d" % agg["veto_count"])
    print("GAP_RATIO: %d/%d" % (agg["gap_pass"], agg["gap_total"]))
    print("GATE: %s" % agg["gate"])
    if demo:
        print("DEMO: score source is %s — 构造演示值，非两名独立评分人实测打分" % source)
        print("DEMO: 「2 名评分人独立打分」这一项尚未完成；补做步骤见 summary.md 第 8 节")
    elif ai_review:
        print("AI_REVIEW: score source is %s — 两个独立 AI 评审员按 rubric.md 背对背打分（互不可见），非人类评分人" % source)
    else:
        print("SCORE_SOURCE: %s" % source)
    return 0


if __name__ == "__main__":
    sys.exit(main())
