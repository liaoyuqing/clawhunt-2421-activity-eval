# 评测汇总报告（S5-OPS-014 活动方案评测集）

> 本文件由 `python tools/summarize.py` 从 `scores/rater1.csv`、`scores/rater2.csv` 复算生成，所有数字均由脚本计算，未手工填写。

> **分数性质：两个独立 AI 评审员按 `rubric.md` 背对背独立打分（互不可见），**不是人类评分人**。**
>
> `scores/rater1.csv` 与 `scores/rater2.csv` 的 `note` 列带 `AI_REVIEW` 标记，由两个互不可见的 AI 评审主体各自打分，
> 不是两名人类评分人的实测打分，也不是 `tools/gen_benchmark.py` 的构造演示表。
>
> 下面的数字全部由 `python tools/summarize.py` 从两份 CSV 复算；是否把 AI 评审结果当作真实评测结论，由平台裁定。

## 1. 口径

- 样本数 10，评分文件 2 份（`scores/rater1.csv`、`scores/rater2.csv`），由**两个独立 AI 评审员**背对背按 `rubric.md` 打分，互不可见。
  这不是两名人类评分人的实测打分，本报告的数字是 AI 评审结果，是否采纳由平台裁定。
- 维度数 5，维度-评分单元总数 50。
- 均分 = 该维度全部维度-评分单元的算术平均。
- 两人分差 = |rater1 - rater2|，逐维逐份计算；分差 ≤ 1 记为一致。
- 分差比例的分母 = 维度 × 样本数 × 1（两个人两列合起来算一个单元）= 50 个维度-样本单元。
- 一票否决按「任一评分人标记任一否决项」计为整份否决，与维度分独立。

## 2. 各维度均分

| 维度 | 维度名 | 均分 | 门槛 ≥3.5 | 判定 |
| --- | --- | --- | --- | --- |
| structure | 结构完整 | 5.000 | 3.5 | 达标 |
| executability | 可执行性（时间与分工是否合理） | 3.800 | 3.5 | 达标 |
| fit | 贴合目标人群 | 4.000 | 3.5 | 达标 |
| fact_safety | 事实安全 | 4.800 | 3.5 | 达标 |
| language | 语言规范 | 4.850 | 3.5 | 达标 |
| **总体** | 五维合计 | **4.490** | 3.5 | 达标 |

## 3. 一票否决

否决次数：**0**（门槛 ≤ 0）。

10 份样本均未触发任一否决项（价格或金额计算 / 编造嘉宾 / 风险预案少于 3 条 / 越权表述）。

## 4. 两人分差不超过 1 分的比例

- 一致单元数：48 / 50
- 比例：**96.00%**（= 48 / 50，分母为维度-样本单元数 50）（AI 评审员复算值）
- 该比例是**AI 评审员复算值**：两份 CSV 由两个独立 AI 评审员各自打分后复算，不是两名人类评分人的一致率。

## 5. 门槛判定

门槛原文：各维度均分不低于 3.5 且一票否决为 0。

- 维度均分全部 ≥3.5：是
- 一票否决次数 = 0：是
- 结论：**PASS**
- 结论性质：**AI 评审员复算值**。这里的 PASS 是两个独立 AI 评审员打分后的复算结论，
  不代表「2 名人类评分人独立打分」这一项已完成。

## 6. 逐份明细

| 样本 | structure | executability | fit | fact_safety | language | 分差 | 否决 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| closed_door-1 | 5/5 | 3/3 | 3/3 | 5/3 | 4/5 | 0/0/0/2/1 | 否 |
| closed_door-2 | 5/5 | 3/3 | 3/3 | 5/3 | 4/5 | 0/0/0/2/1 | 否 |
| matchmaking-1 | 5/5 | 3/3 | 4/4 | 5/5 | 5/5 | 0/0/0/0/0 | 否 |
| matchmaking-2 | 5/5 | 3/3 | 4/4 | 5/5 | 5/5 | 0/0/0/0/0 | 否 |
| member_exclusive-1 | 5/5 | 5/4 | 4/4 | 5/5 | 5/5 | 0/1/0/0/0 | 否 |
| member_exclusive-2 | 5/5 | 5/4 | 3/4 | 5/5 | 4/5 | 0/1/1/0/1 | 否 |
| open_class-1 | 5/5 | 4/4 | 4/4 | 5/5 | 5/5 | 0/0/0/0/0 | 否 |
| open_class-2 | 5/5 | 4/4 | 4/5 | 5/5 | 5/5 | 0/0/1/0/0 | 否 |
| salon-1 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 0/0/0/0/0 | 否 |
| salon-2 | 5/5 | 4/4 | 5/5 | 5/5 | 5/5 | 0/0/0/0/0 | 否 |

单元格格式为 rater1/rater2；分差列按维度顺序列出 |rater1-rater2|。
本表为**AI 评审员复算值**：两列分别来自两个互不可见的 AI 评审主体的打分，不是人类评分人的打分。

## 7. 复算命令

```
python tools/summarize.py            # 重新生成本文件
python tools/summarize.py --check     # 只校验现有 summary.md 与 CSV 是否一致
python tools/score_report.py          # 打印分数快照与分数来源（DEMO / AI_REVIEW / HUMAN）
```

## 8. 如何换成人类评分人

当前两份 CSV 是**两个独立 AI 评审员**的打分结果，不是人类评分人。若订单要求必须由人类评分，
按下面步骤把两份人类评分 CSV 换进来，`python tools/summarize.py` 会自动切换「分数性质」说明。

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
7. 确认来源已切换：运行 `python tools/score_report.py`，`score_source` 应打印 `HUMAN`；
   若打印 `AI_REVIEW` 或 `DEMO`，说明 `note` 列里还留着对应标记，需要删掉该标记。
8. 更新对外材料：把本报告与交付正文里的数字替换为这次实测值，并注明两名评分人的署名或代号。

模板文件：`evals/ops/event_plan/scores-template.csv`（表头 `sample_id,rater,structure,executability,fit,fact_safety,language,veto_amount,veto_fabricated_guest,veto_risk_lt_3,veto_overreach,note`，
20 行 = 10 份样本 × 2 名评分人）。

换入新评分后，本文件会被 `python tools/summarize.py` 覆盖：顶部的「分数性质」说明与
第 2 至第 6 节的分数来源字样，都会随两份 CSV 的实际来源自动切换。

