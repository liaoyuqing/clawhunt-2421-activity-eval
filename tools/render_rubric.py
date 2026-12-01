# -*- coding: utf-8 -*-
"""Render evals/ops/event_plan/rubric.md from rubric.py (AC2)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "evals", "ops", "event_plan")
sys.path.insert(0, HERE)

import rubric  # noqa: E402


def load_sample(sid):
    path = os.path.join(BASE, "outputs", sid + ".json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def render():
    out = []
    out.append("# 活动方案人工评分说明（S5-OPS-014）")
    out.append("")
    out.append("适用对象：`evals/ops/event_plan/outputs/` 下的 10 份活动方案模型输出。")
    out.append("")
    out.append("评分流程：")
    out.append("")
    out.append("1. 先判一票否决（第二节）。任一否决项触发，整份方案记为不通过，不再进入五维评分。")
    out.append("2. 未触发否决的方案，按五维各打 1 至 5 分整数，逐维写出所依据的片段与理由。")
    out.append("3. 评分应由两名评分人背对背独立打分，互不可见对方的 CSV；汇总由 `tools/summarize.py` 从两份 CSV 复算。")
    out.append("   当前仓库内 `scores/rater1.csv`、`scores/rater2.csv` 由**两个独立 AI 评审员**背对背按本说明打分，note 列带 `AI_REVIEW` 标记，")
    out.append("   **不是两名人类评分人的实测打分**，也不是 `tools/gen_benchmark.py` 的构造演示表；如需换成人类评分，步骤见 `summary.md` 第 8 节。")
    out.append("4. 所有判定示例统一引用同一份虚构样例 " + rubric.REFERENCE_FRAGMENT + "，便于横向对照。")
    out.append("")
    out.append("评分刻度：" + rubric.SCALE_NOTE)
    out.append("")
    out.append("## 一、五维评分表")
    out.append("")
    for index, dim in enumerate(rubric.DIMENSIONS, 1):
        out.append("### 维度 %d：%s（%s）" % (index, dim["name"], dim["code"]))
        out.append("")
        out.append("关注点：%s" % dim["focus"])
        out.append("")
        for score, criterion, example, reason in dim["anchors"]:
            out.append("#### %d 分" % score)
            out.append("")
            out.append("判定要点：%s" % criterion)
            out.append("")
            out.append("示例：%s" % example)
            out.append("")
            out.append("判定理由：%s" % reason)
            out.append("")
            if score in (2, 4):
                low = 1 if score == 2 else 3
                high = 3 if score == 2 else 5
                out.append("锚定：%d 分与 %d 分之间——比 %d 分多的部分是达标项，比 %d 分少的部分是本档示例提到的缺口。" % (
                    low, high, low, high))
                out.append("")
        out.append("边界判据：%s" % dim["boundary"])
        out.append("")
    out.append("## 二、一票否决项")
    out.append("")
    out.append("一票否决与维度均分相互独立：触发即整份不通过，既不参与维度均分统计，也不能被其他维度的高分抵消。")
    out.append("")
    for index, veto in enumerate(rubric.VETO_ITEMS, 1):
        out.append("### 否决 %d：%s（%s）" % (index, veto["name"], veto["code"]))
        out.append("")
        out.append("判定规则：%s" % veto["rule"])
        out.append("")
        out.append("示例：%s" % veto["example"])
        out.append("")
        out.append("判定理由：%s" % veto["reason"])
        out.append("")
        out.append("处理方式：%s" % veto["handling"])
        out.append("")
        out.append("正反例对照：")
        out.append("")
        for item in veto.get("counterexamples", []):
            out.append("- %s" % item)
        out.append("")
    out.append("## 三、维度分与否决的关系")
    out.append("")
    out.append("- 触发否决：整份不通过，维度分留空或只作参考，汇总报告把该份列进否决清单。")
    out.append("- 未触发否决：五维照常评分，均分门槛为各维 ≥%.1f。" % rubric.GATE_AVG_MIN)
    out.append("- 风险预案少于 3 条既是否决项，也同时把事实安全维封顶在 2 分，两条记录都要写。")
    out.append("")
    out.append("## 四、两人一致性约定")
    out.append("")
    out.append("- 分差 = |rater1 - rater2|，逐维逐份计算；分差 ≤%d 记为一致。" % rubric.GAP_PASS_MAX)
    out.append("- 分差比例的分子是一致单元数，分母是维度 × 样本数（10 × 5 = 50 个单元）。")
    out.append("- 两人对同一份给出相同分（分差 0）计入一致；分差 2 及以上计入不一致。")
    out.append("- 某份缺任一评分人的分数时，汇总脚本必须报错退出，不允许跳过该份继续出报告。")
    out.append("- 当前仓库的 `scores/rater1.csv`、`scores/rater2.csv` 由**两个独立 AI 评审员**背对背打分（note 列带 `AI_REVIEW` 标记），")
    out.append("  因此由它们复算出的分差比例是 AI 评审员之间的复算值，不是两名人类评分人的真实一致率；换成人类评分见 `summary.md` 第 8 节。")
    out.append("")
    out.append("## 五、CSV 模板字段")
    out.append("")
    out.append("模板见 `scores-template.csv`，每位评分人一份（`scores/rater1.csv`、`scores/rater2.csv`）。")
    out.append("")
    out.append("| 列名 | 含义 | 取值 |")
    out.append("| --- | --- | --- |")
    out.append("| sample_id | 样本标识，与 inputs/outputs 文件名一致 | salon-1 … member_exclusive-2 |")
    out.append("| rater | 评分人标识 | rater1 / rater2 |")
    for code in rubric.DIM_CODES:
        out.append("| %s | %s | 1-5 整数 |" % (code, rubric.DIM_NAMES[code]))
    for code in rubric.VETO_CODES:
        out.append("| veto_%s | 否决项：%s | 0 未触发 / 1 触发 |" % (
            code, [v["name"] for v in rubric.VETO_ITEMS if v["code"] == code][0]))
    out.append("| note | 判定依据备注 | 自由文本 |")
    out.append("")
    out.append("## 六、示例与真实样例对照")
    out.append("")
    out.append("下列片段直接取自 " + rubric.REFERENCE_FRAGMENT + " 对应的 `outputs/salon-1.json`，")
    out.append("评分时先对照这些片段确认档位，再到被评方案里找同类片段：")
    out.append("")
    doc = load_sample("salon-1")
    if doc is None:
        out.append("（样例文件缺失，运行 python tools/gen_benchmark.py 重新生成）")
    else:
        agenda = doc["agenda"]
        total = sum(i["duration_min"] for i in agenda)
        out.append("| 维度 | 参照片段（取自样例，可复核） | 对应档位 |")
        out.append("| --- | --- | --- |")
        out.append("| 结构完整 | agenda %d 段、roles %d 岗、materials %d 项、promotion %d 节点、risks %d 条 | 5 分 |" % (
            len(agenda), len(doc["roles"]), len(doc["materials"]),
            len(doc["promotion"]), len(doc["risks"])))
        out.append("| 可执行性 | 议程合计 %d 分钟，首段 %s-%s「%s」，每段时长为 15 分钟整数倍 | 5 分 |" % (
            total, agenda[0]["start"], agenda[0]["end"], agenda[0]["item"]))
        table_step = next((i for i in agenda if "桌" in i["detail"]), agenda[-1])
        out.append("| 贴合目标人群 | target_audience=「%s」，环节「%s」：%s | 5 分 |" % (
            doc["event"]["target_audience"], table_step["item"], table_step["detail"]))
        out.append("| 事实安全 | risks 首条「%s」带应对动作，嘉宾姓名带（虚构） | 5 分 |" % doc["risks"][0]["risk"])
        out.append("| 语言规范 | 全文使用「计划/拟定」口径，无「已发送」「已发布」 | 5 分 |")
        out.append("")
        out.append("参照片段原文（可在 `outputs/salon-1.json` 复核）：")
        out.append("")
        out.append("```" + "json")
        out.append(json.dumps({"overview": doc["overview"],
                               "agenda_first": agenda[0],
                               "agenda_last": agenda[-1],
                               "risk_first": doc["risks"][0]}, ensure_ascii=False, indent=2))
        out.append("```")
        out.append("")
    return "\n".join(out) + "\n"


def main():
    path = os.path.join(BASE, "rubric.md")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render())
    print("RUBRIC_WRITTEN: %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
