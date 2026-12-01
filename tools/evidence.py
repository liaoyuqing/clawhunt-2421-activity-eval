# -*- coding: utf-8 -*-
"""Produce the machine-readable evidence under docs/checks/ (and artifacts/).

    python tools/evidence.py

Writes
  docs/checks/ac-points.log     one line per assertion: AC编号|状态项|期望值|实测值|证据文件
  docs/checks/ac1-structure.log raw stdout of the structure checker
  docs/checks/ac2-rubric.log    raw stdout of the rubric checker
  docs/checks/ac3-summary.log   raw stdout of the summary checker + summary --check
  docs/checks/ac4-fiction.log   raw stdout of the fiction/PII scanner (incl. negative control)
  docs/checks/pytest.log        raw pytest output
  docs/checks/env.log           interpreter and package versions
  evals/ops/event_plan/artifacts/{structure,rubric,summary,fiction}.txt  human-readable evidence
"""
import json
import os
import platform
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "evals", "ops", "event_plan")
CHECKS = os.path.join(REPO, "docs", "checks")
sys.path.insert(0, HERE)

import report  # noqa: E402
ARTIFACTS = os.path.join(BASE, "artifacts")
sys.path.insert(0, HERE)

EXPECT = {
    "ac1.inputs_count": "inputs/*.json 数量 = 10",
    "ac1.outputs_count": "outputs/*.json 数量 = 10",
    "ac1.basename_match": "两目录 basename 集合相等",
    "ac1.type_count.salon": "沙龙分享类型份数 = 2",
    "ac1.type_count.matchmaking": "资源对接会类型份数 = 2",
    "ac1.type_count.closed_door": "闭门会类型份数 = 2",
    "ac1.type_count.open_class": "公开课类型份数 = 2",
    "ac1.type_count.member_exclusive": "会员专享活动类型份数 = 2",
    "ac1.type_enum": "输入 type 取值只在 5 类枚举内",
    "ac1.input_fields": "12 个必填字段全部存在且非空（constraints/past_stats 允许空值但键存在）",
    "ac1.time_window": "end_at > start_at 且 capacity >= expected_attendees",
    "ac1.output_elements": "每份输出五要素（议程/分工/物料/节奏/风险）均非空",
    "ac1.risk_min3": "风险预案 >= 3 条",
    "ac1.agenda_15min": "每个议程段落时长为 15 分钟整数倍",
    "ac1.io_consistent": "输出与同名输入的 event_title/type 一致",
    "ac1.schema_valid": "10 份输出全部通过 output.schema.json 校验",
    "ac2.dimension_count": "评分说明含 5 个维度",
    "ac2.score_blocks_total": "维度×分值示例块 >= 25",
    "ac2.every_dimension_full": "每维 1/2/3/4/5 五档齐全",
    "ac2.block_triplet": "每块都含判定要点 + 判定示例 + 判定理由",
    "ac2.anchor_2_4": "2 分与 4 分均有锚定描述",
    "ac2.veto_items": "4 条一票否决项逐字出现",
    "ac2.veto_count": "否决小节数 = 4",
    "ac2.csv_header": "CSV 模板表头含 5 维 + 4 否决 + 评分人 + sample_id",
    "ac2.avg_gate_documented": "门槛（各维均分 >= 3.5）写入说明",
    "ac2.example_shared_source": "所有判定示例锚定同一份虚构样例 salon-1",
    "ac2.reference_fragment_in_samples": "锚定的样例文件真实存在",
    "ac3.mean.structure": "该维均分出现在汇总报告中（来源按 note 列标记如实标注）",
    "ac3.mean.executability": "该维均分出现在汇总报告中（来源按 note 列标记如实标注）",
    "ac3.mean.fit": "该维均分出现在汇总报告中（来源按 note 列标记如实标注）",
    "ac3.mean.fact_safety": "该维均分出现在汇总报告中（来源按 note 列标记如实标注）",
    "ac3.mean.language": "该维均分出现在汇总报告中（来源按 note 列标记如实标注）",
    "ac3.veto_count": "汇总报告写明一票否决次数（来源按 note 列标记如实标注）",
    "ac3.gap_denominator": "分差比例分母 = 50（10 份 × 5 维）",
    "ac3.gap_ratio": "分差 <= 1 分的比例与 CSV 复算一致（来源按 note 列标记如实标注）",
    "ac3.gate_line": "门槛判定行（PASS/FAIL）存在且与复算一致（来源按 note 列标记如实标注）",
    "ac3.threshold_text": "门槛阈值原文写入报告",
    "ac3.per_sample_rows": "10 份逐份明细齐全（来源按 note 列标记如实标注）",
    "ac3.threshold_text": "门槛阈值原文写入报告",
    "ac3.missing_rater_raises": "缺一人评分时脚本报错退出，不静默跳过",
    "ac3.demo_disclosure": "汇总报告如实标注分数来源：DEMO 写明「构造演示值、尚未完成」，AI_REVIEW 写明「两个独立 AI 评审员、非人类评分人」并给出换人类步骤",
}


def run(args, cwd=REPO, env=None):
    full_env = dict(os.environ)
    full_env["PYTHONIOENCODING"] = "utf-8"
    if env:
        full_env.update(env)
    proc = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=full_env)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def main():
    os.makedirs(CHECKS, exist_ok=True)
    os.makedirs(ARTIFACTS, exist_ok=True)
    python = sys.executable
    rows = []

    # --- environment
    from importlib import metadata
    import pytest as pytest_pkg
    env_lines = [
        "python: %s" % platform.python_version(),
        "platform: %s" % platform.platform(),
        "jsonschema: %s" % metadata.version("jsonschema"),
        "pytest: %s" % pytest_pkg.__version__,
        "repository: %s" % REPO,
    ]
    write(os.path.join(CHECKS, "env.log"), "\n".join(env_lines) + "\n")

    # --- AC1
    code1, out1 = run([python, "tools/check_fixtures.py", "--structure", "--json"])
    data1 = json.loads(out1)
    write(os.path.join(CHECKS, "ac1-structure.log"),
          "command: python tools/check_fixtures.py --structure --json\nexit: %d\n\n%s" % (code1, out1))
    _, human1 = run([python, "tools/check_fixtures.py", "--structure"])
    write(os.path.join(ARTIFACTS, "structure.txt"), "exit: %d\n\n%s" % (code1, human1))

    # --- AC2 / AC3
    code2, out2 = run([python, "tools/check_rubric.py", "--all", "--json"])
    data2 = json.loads(out2)
    write(os.path.join(CHECKS, "ac2-rubric.log"),
          "command: python tools/check_rubric.py --rubric --json\nexit: %d\n\n%s" % (code2, out2))
    _, human2 = run([python, "tools/check_rubric.py", "--rubric"])
    write(os.path.join(ARTIFACTS, "rubric.txt"), "exit: %d\n\n%s" % (code2, human2))
    code3, out3 = run([python, "tools/summarize.py", "--check"])
    _, human3 = run([python, "tools/check_rubric.py", "--summary"])
    _, src3 = run([python, "tools/score_report.py"])
    write(os.path.join(CHECKS, "ac3-summary.log"),
          "command: python tools/summarize.py --check\nexit: %d\n%s\n"
          "command: python tools/check_rubric.py --summary\n\n%s\n"
          "command: python tools/score_report.py\n\n%s" % (code3, out3, human3, src3))
    write(os.path.join(ARTIFACTS, "summary.txt"),
          "exit: %d\n\n%s\ncommand: python tools/score_report.py\n\n%s" % (code3, human3, src3))

    # --- AC4
    code4, out4 = run([python, "tools/check_fiction.py", "--negative", "--json"])
    data4 = json.loads(out4)
    write(os.path.join(CHECKS, "ac4-fiction.log"),
          "command: python tools/check_fiction.py --negative --json\nexit: %d\n\n%s" % (code4, out4))
    _, human4 = run([python, "tools/check_fiction.py", "--negative"])
    write(os.path.join(ARTIFACTS, "fiction.txt"), "exit: %d\n\n%s" % (code4, human4))

    # --- tests
    code5, out5 = run([python, "-m", "pytest", "-v"])
    write(os.path.join(CHECKS, "pytest.log"), "command: python -m pytest -v\nexit: %d\n\n%s" % (code5, out5))
    summary_line = [l for l in out5.splitlines() if " passed" in l or " failed" in l]
    passed = summary_line[-1].strip() if summary_line else "see pytest.log"

    # --- aggregate rows
    for item in data1["checks"] + data2["checks"]:
        name = item["check"]
        ac = name.split(".")[0].upper()
        log = {"AC1": "ac1-structure.log", "AC2": "ac2-rubric.log",
               "AC3": "ac3-summary.log", "AC4": "ac4-fiction.log"}[ac]
        expect = EXPECT.get(name, "断言通过")
        actual = "PASS" if item["ok"] else ("FAIL: " + item["detail"])
        rows.append([ac, name.split(".", 1)[1], expect, actual, "docs/checks/" + log])
    score_source = report.detect_score_source()
    if score_source == report.DEMO_SOURCE:
        src_detail = "DEMO（构造演示值：非两名独立评分人实测打分；「2 名评分人独立打分」尚未完成）"
    elif score_source == report.AI_REVIEW_SOURCE:
        src_detail = "AI_REVIEW（两个独立 AI 评审员背对背打分的复算值，非人类评分人）"
    else:
        src_detail = "HUMAN（scores/*.csv 已由两名人类评分人填写，无 DEMO / AI_REVIEW 标记）"
    rows.append(["AC3", "score_source", "分数来源如实标注：构造演示值 / 人工评分", src_detail,
                 "docs/checks/ac3-summary.log"])
    rows.append(["AC4", "files_scanned", "扫描 20 个文件（10 输入 + 10 输出）",
                 str(data4["files_scanned"]), "docs/checks/ac4-fiction.log"])
    rows.append(["AC4", "violations", "violations = 0",
                 str(data4["violations"]), "docs/checks/ac4-fiction.log"])
    rows.append(["AC4", "negative_control", "反例必须被扫出 >= 1 条违规（证明检查会变红）",
                 "%d 条（%s）" % (data4["negative"]["violations"], ",".join(data4["negative"]["rules"])),
                 "docs/checks/ac4-fiction.log"])
    rows.append(["AC1-AC4", "pytest", "全部用例通过，退出码 0",
                 "%s，exit=%d" % (passed, code5), "docs/checks/pytest.log"])

    log_lines = ["AC编号|状态项|期望值|实测值|证据文件"]
    for row in rows:
        log_lines.append("|".join(row))
    write(os.path.join(CHECKS, "ac-points.log"), "\n".join(log_lines) + "\n")

    failed = [r for r in rows if r[3].startswith("FAIL")]
    print("rows: %d, failed: %d" % (len(rows), len(failed)))
    print("pytest: %s" % passed)
    print("ac-points.log: %s" % os.path.join(CHECKS, "ac-points.log"))
    return 0 if not failed and code1 == 0 and code2 == 0 and code3 == 0 and code4 == 0 and code5 == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
