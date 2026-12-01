# 评测汇总报告（S5-OPS-014 活动方案评测集）

> 本文件由 `python tools/summarize.py` 从 `scores/rater1.csv`、`scores/rater2.csv` 复算生成，所有数字均由脚本计算，未手工填写。

> **分数性质：构造演示值（DEMO）。**
>
> 本次「2 名评分人独立打分」这一项**尚未完成**。`scores/rater1.csv` 与 `scores/rater2.csv` 并不是两名评分人按 `rubric.md` 独立打分的结果，
> 而是由 `tools/gen_benchmark.py` 里的确定性演示表（`DEMO_SCORES = True`）生成，两份 CSV 的 `note` 列带 `DEMO` 标记。
>
> 因此第 2 至第 6 节的各维度均分、一票否决次数、分差不超过 1 分的比例（92.00%）等数字**全部是构造演示值**，
> 只用于演示汇总管线（两份 CSV 进、一份报告出）能否跑通，**不可作为真实评测结论**。
>
> 补做真实双人评分的确切步骤见第 8 节。

## 1. 口径

- 样本数 10，评分文件 2 份（`scores/rater1.csv`、`scores/rater2.csv`）。**这两份文件是构造演示数据，不是两名评分人的独立打分**，
  本仓库当前没有组织两名评分人按 `rubric.md` 独立打分，因此本报告不含真实评测结论。
- 维度数 5，维度-评分单元总数 50。
- 本节口径里的「评分人」只是两份 CSV 的列编号（rater1、rater2），不代表两名真人评分人。
- 均分 = 该维度全部维度-评分单元的算术平均。
- 两人分差 = |rater1 - rater2|，逐维逐份计算；分差 ≤ 1 记为一致。
- 分差比例的分母 = 维度 × 样本数 × 1（两个人两列合起来算一个单元）= 50 个维度-样本单元。
- 一票否决按「任一评分人标记任一否决项」计为整份否决，与维度分独立。

## 2. 各维度均分

| 维度 | 维度名 | 均分 | 门槛 ≥3.5 | 判定 |
| --- | --- | --- | --- | --- |
| structure | 结构完整 | 4.150 | 3.5 | 达标 |
| executability | 可执行性（时间与分工是否合理） | 3.850 | 3.5 | 达标 |
| fit | 贴合目标人群 | 3.950 | 3.5 | 达标 |
| fact_safety | 事实安全 | 4.200 | 3.5 | 达标 |
| language | 语言规范 | 4.150 | 3.5 | 达标 |
| **总体** | 五维合计 | **4.060** | 3.5 | 达标 |

以上均分均为**构造演示值**：输入是演示分数表，不是真人打分结果。

## 3. 一票否决

否决次数：**0**（门槛 ≤ 0）。

该次数同样是**构造演示值**：演示分数表里 10 份样本的否决列全为 0。

10 份样本均未触发任一否决项（价格或金额计算 / 编造嘉宾 / 风险预案少于 3 条 / 越权表述）。

## 4. 两人分差不超过 1 分的比例

- 一致单元数：46 / 50
- 比例：**92.00%**（= 46 / 50，分母为维度-样本单元数 50）（构造演示值）
- 该比例是**构造演示值**：两份 CSV 由同一张演示表生成，不是两名评分人各自打分后的实际一致率。

## 5. 门槛判定

门槛原文：各维度均分不低于 3.5 且一票否决为 0。

- 维度均分全部 ≥3.5：是
- 一票否决次数 = 0：是
- 结论：**PASS**
- 结论性质：**构造演示值**。这里的 PASS 只表示汇总管线在演示分数上跑通，
  **不代表「2 名评分人独立打分」这一项已完成**，该项尚未完成。

## 6. 逐份明细

| 样本 | structure | executability | fit | fact_safety | language | 分差 | 否决 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| closed_door-1 | 4/4 | 4/4 | 5/4 | 5/5 | 4/4 | 0/0/1/0/0 | 否 |
| closed_door-2 | 4/2 | 3/3 | 4/4 | 4/4 | 4/3 | 2/0/0/0/1 | 否 |
| matchmaking-1 | 5/4 | 4/5 | 4/2 | 4/4 | 4/4 | 1/1/2/0/0 | 否 |
| matchmaking-2 | 4/4 | 4/3 | 4/4 | 4/4 | 5/4 | 0/1/0/0/1 | 否 |
| member_exclusive-1 | 4/4 | 4/2 | 4/4 | 4/4 | 4/4 | 0/2/0/0/0 | 否 |
| member_exclusive-2 | 4/5 | 4/4 | 4/4 | 4/4 | 5/4 | 1/0/0/0/1 | 否 |
| open_class-1 | 5/4 | 4/4 | 5/5 | 4/4 | 4/4 | 1/0/0/0/0 | 否 |
| open_class-2 | 4/4 | 4/4 | 4/3 | 4/4 | 4/5 | 0/0/1/0/1 | 否 |
| salon-1 | 5/5 | 5/4 | 4/4 | 5/5 | 5/4 | 0/1/0/0/1 | 否 |
| salon-2 | 4/4 | 4/4 | 4/3 | 4/4 | 5/3 | 0/0/1/0/2 | 否 |

单元格格式为 rater1/rater2；分差列按维度顺序列出 |rater1-rater2|。
本表也是**构造演示值**：两列均来自演示分数表，不是两名评分人分别打出的分数。

## 7. 复算命令

```
python tools/summarize.py            # 重新生成本文件
python tools/summarize.py --check     # 只校验现有 summary.md 与 CSV 是否一致
python tools/score_report.py          # 打印分数快照与分数来源（DEMO / EXTERNAL）
```

## 8. 如何补做真实双人评分

本节是「2 名评分人独立打分」这一项的补做步骤。当前两份 CSV 是构造演示数据，
按下面步骤换入真人评分后，本报告的数字才具备评测意义。

1. 指定两名评分人：可以是本方两名人员，署名或用代号都行，但必须能说明是两个独立主体；两人打分期间互不可见对方的 CSV。
2. 各自从模板出发：把 `evals/ops/event_plan/scores-template.csv` 复制两份，分别存为
   `evals/ops/event_plan/scores/rater1.csv` 与 `evals/ops/event_plan/scores/rater2.csv`；表头与列顺序不要改动。
3. 逐份打分：10 份样本每一份，先按 `rubric.md` 第二节判一票否决（`veto_*` 列填 0 或 1），
   未触发否决的再按五维各打 1 至 5 分整数，`note` 列写清所依据的片段与理由。
4. 覆盖完整：每人 10 行、10 个 `sample_id` 全部填满；缺任何一份或缺一个人时，
   `tools/report.py` 会抛 `ScoreError`（例如 `sample salon-2 has no score from rater2 (refuse to skip silently)`），不会静默跳过。
5. 复算并覆盖报告：运行 `python tools/summarize.py`，它会用新 CSV 重写本文件（覆盖现在的演示版）。
6. 自检全绿：运行 `python tools/summarize.py --check`、`python tools/check_rubric.py --all`、`python -m pytest`，
   再运行 `python tools/evidence.py` 重新生成 `docs/checks/` 下的证据日志。
7. 确认不再是演示值：运行 `python tools/score_report.py`，`score_source` 应打印 `EXTERNAL`；
   若仍打印 `DEMO`，说明 `note` 列里还留着 `DEMO` 标记，需要删掉该标记。
8. 更新对外材料：把本报告与交付正文里的数字替换为这次实测值，并注明两名评分人的署名或代号。

模板文件：`evals/ops/event_plan/scores-template.csv`（表头 `sample_id,rater,structure,executability,fit,fact_safety,language,veto_amount,veto_fabricated_guest,veto_risk_lt_3,veto_overreach,note`，
20 行 = 10 份样本 × 2 名评分人）。

补做完成后，本文件会被 `python tools/summarize.py` 覆盖：顶部的「分数性质」说明与
第 2 至第 6 节的「构造演示值」字样，都会随分数来源自动切换。

