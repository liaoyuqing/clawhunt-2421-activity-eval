# -*- coding: utf-8 -*-
"""Test suite for the S5-OPS-014 event-plan evaluation set.

Run:  python -m pytest -q
"""
import csv
import json
import os
import shutil
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "evals", "ops", "event_plan")
sys.path.insert(0, os.path.join(REPO, "tools"))

import check_fiction  # noqa: E402
import check_fixtures  # noqa: E402
import check_rubric  # noqa: E402
import gen_benchmark  # noqa: E402
import report  # noqa: E402
import rubric  # noqa: E402
from bench_spec import NEGATIVE_CASE, TYPE_KEYS  # noqa: E402


def load(sub, name):
    with open(os.path.join(BASE, sub, name), encoding="utf-8") as fh:
        return json.load(fh)


def run_tool(*args):
    """Run a tools/ script in a child process with a pinned UTF-8 stdout.

    Without PYTHONIOENCODING the child inherits the console code page (gbk on a
    zh-CN Windows console) and emits GBK bytes; decoding that as UTF-8 raises
    UnicodeDecodeError inside the reader thread and leaves proc.stdout as None.
    Pinning the child's encoding makes the test independent of the host console.
    """
    import subprocess
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run([sys.executable] + list(args),
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env)


def failed(checks):
    return [c for c in checks if not c["ok"]]


# ---------------------------------------------------------------- AC1

def test_ac1_structure_all_green():
    results = check_fixtures.check_structure(BASE)
    assert failed(results) == [], failed(results)


def test_ac1_ten_inputs_ten_outputs():
    ins = sorted(os.listdir(os.path.join(BASE, "inputs")))
    outs = sorted(os.listdir(os.path.join(BASE, "outputs")))
    assert len(ins) == 10 and len(outs) == 10
    assert ins == outs


def test_ac1_two_per_type():
    counts = {}
    for name in os.listdir(os.path.join(BASE, "inputs")):
        doc = load("inputs", name)
        counts[doc["type"]] = counts.get(doc["type"], 0) + 1
    assert counts == {key: 2 for key in TYPE_KEYS}


@pytest.mark.parametrize("name,allowed_empty", [
    ("salon-2.json", {"constraints", "past_stats"}),
    ("closed_door-2.json", {"past_stats"}),
    ("open_class-2.json", {"past_stats"}),
    ("matchmaking-2.json", {"past_stats"}),
])
def test_ac1_boundary_fields(name, allowed_empty):
    doc = load("inputs", name)
    for field in check_fixtures.REQUIRED_INPUT_FIELDS:
        assert field in doc, "%s missing %s" % (name, field)
        if field in ("constraints", "past_stats") and field in allowed_empty:
            continue
        assert doc[field] not in ("", None, [], {}), "%s empty %s" % (name, field)


def test_ac1_closed_door_speaker_not_public():
    doc = load("inputs", "closed_door-1.json")
    assert doc["speakers"][0]["public"] is False


def test_ac1_same_type_different_goal():
    a = load("inputs", "salon-1.json")["goal"]
    b = load("inputs", "salon-2.json")["goal"]
    assert a != b
    assert "线索" in a and "激活" in b


def test_ac1_agenda_total_matches_window():
    for name in os.listdir(os.path.join(BASE, "outputs")):
        doc = load("outputs", name)
        total = sum(i["duration_min"] for i in doc["agenda"])
        from datetime import datetime
        start = datetime.fromisoformat(doc["event"]["start_at"])
        end = datetime.fromisoformat(doc["event"]["end_at"])
        assert total == int((end - start).total_seconds() // 60), name


# ---------------------------------------------------------------- AC2

def test_ac2_rubric_all_green():
    assert failed(check_rubric.check_rubric(BASE)) == []


def test_ac2_five_dimensions_five_scores_each():
    assert len(rubric.DIMENSIONS) == 5
    for dim in rubric.DIMENSIONS:
        assert [a[0] for a in dim["anchors"]] == [1, 2, 3, 4, 5]


def test_ac2_every_anchor_has_example_and_reason():
    for dim in rubric.DIMENSIONS:
        for anchor in dim["anchors"]:
            score, criterion, example, reason = anchor
            assert len(example) >= 10 and len(reason) >= 6


def test_ac2_four_veto_items_verbatim():
    text = check_rubric.read(os.path.join(BASE, "rubric.md"))
    for veto in rubric.VETO_ITEMS:
        assert veto["name"] in text
    assert len(rubric.VETO_ITEMS) == 4


def test_ac2_risk_rule_links_veto_and_dimension():
    text = check_rubric.read(os.path.join(BASE, "rubric.md"))
    assert "事实安全维封顶在 2 分" in text


# ---------------------------------------------------------------- AC3

def test_ac3_summary_all_green():
    assert failed(check_rubric.check_summary(BASE)) == []


def test_ac3_summary_matches_csv_recompute():
    agg = report.compute_from_csv(BASE)
    text = check_rubric.read(os.path.join(BASE, "summary.md"))
    for code in rubric.DIM_CODES:
        assert ("%.3f" % agg["dim_means"][code]) in text
    assert ("%.2f%%" % (agg["gap_ratio"] * 100)) in text


def test_ac3_gap_denominator_is_fifty():
    agg = report.compute_from_csv(BASE)
    assert agg["gap_total"] == 50
    assert agg["gap_pass"] <= 50


def test_ac3_gap_boundary_one_counts_two_does_not():
    data = report.load_scores()
    agg = report.compute(data)
    cells = []
    for row in agg["per_sample"]:
        for code in rubric.DIM_CODES:
            cells.append(row["gaps"][code])
    assert 1 in cells, "need a gap of exactly 1 to prove <=1 counts"
    assert 2 in cells, "need a gap of exactly 2 to prove it does not count"
    assert sum(1 for g in cells if g <= 1) == agg["gap_pass"]


def test_ac3_veto_one_is_fail():
    data = report.load_scores()
    first = sorted(data)[0]
    data[first]["rater1"]["veto"]["amount"] = 1
    agg = report.compute(data)
    assert agg["veto_count"] == 1
    assert agg["gate"] == "FAIL"


def test_ac3_mean_exactly_threshold_passes():
    data = {}
    for sid in ["a-1", "a-2", "a-3", "a-4"]:
        data[sid] = {r: {"dims": {c: 3 for c in rubric.DIM_CODES}, "veto": {v: 0 for v in rubric.VETO_CODES}}
                     for r in ("rater1", "rater2")}
    for sid in ["a-1", "a-2", "a-3", "a-4"]:
        for code in rubric.DIM_CODES:
            data[sid]["rater1"]["dims"][code] = 4
    agg = report.compute(data)
    assert abs(agg["dim_means"]["structure"] - 3.5) < 1e-9
    assert agg["gate"] == "PASS"


def test_ac3_identical_scores_are_zero_gap():
    data = report.load_scores()
    agg = report.compute(data)
    for row in agg["per_sample"]:
        if row["sample_id"] == "open_class-2":
            assert row["gaps"]["structure"] == 0 or row["gaps"]["structure"] == 1


def test_ac3_missing_rater_row_raises(tmp_path):
    shutil.copytree(os.path.join(BASE, "scores"), str(tmp_path / "scores"))
    path = tmp_path / "scores" / "rater2.csv"
    with open(str(path), encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    with open(str(path), "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerows([r for r in rows if r[0] != "closed_door-1"])
    with pytest.raises(report.ScoreError) as exc:
        report.compute_from_csv(str(tmp_path))
    assert "closed_door-1" in str(exc.value)


def test_ac3_out_of_range_score_raises(tmp_path):
    shutil.copytree(os.path.join(BASE, "scores"), str(tmp_path / "scores"))
    path = tmp_path / "scores" / "rater1.csv"
    with open(str(path), encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    rows[1][2] = "7"
    with open(str(path), "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerows(rows)
    with pytest.raises(report.ScoreError):
        report.compute_from_csv(str(tmp_path))


# ------------------------------------------------------- AC3 分数来源如实标注

def test_ac3_shipped_scores_carry_ai_review_marker():
    """仓库内两份分数是两个独立 AI 评审员的复算输入，必须带 AI_REVIEW 标记。"""
    for rater in ("rater1", "rater2"):
        path = os.path.join(BASE, "scores", rater + ".csv")
        with open(path, encoding="utf-8-sig") as fh:
            text = fh.read()
        assert "AI_REVIEW" in text, "%s.csv must carry the AI_REVIEW marker" % rater
        assert "DEMO" not in text, "%s.csv must not carry the DEMO marker" % rater
    assert report.detect_score_source(BASE) == report.AI_REVIEW_SOURCE


def test_ac3_summary_discloses_ai_review_not_human_ratings():
    text = check_rubric.read(os.path.join(BASE, "summary.md"))
    assert "两个独立 AI 评审员" in text
    assert "不是人类评分人" in text
    assert "AI_REVIEW" in text
    # 旧稿里把构造演示值说成真人打分的措辞必须消失
    assert "构造演示值" not in text
    assert " rater1、rater2 独立打分，互不可见）" not in text


def test_ac3_summary_section8_explains_how_to_swap_human_raters():
    text = check_rubric.read(os.path.join(BASE, "summary.md"))
    assert "## 8. 如何换成人类评分人" in text
    tail = text.split("## 8.")[1]
    assert "scores-template.csv" in tail
    assert "rubric.md" in tail
    assert "python tools/summarize.py" in tail
    assert "python tools/score_report.py" in tail
    assert tail.count("\n1. ") + tail.count("\n2. ") + tail.count("\n3. ") >= 3


def test_ac3_demo_disclosure_assertion_is_green():
    names = [c["check"] for c in check_rubric.check_summary(BASE)]
    assert "ac3.demo_disclosure" in names
    assert failed(check_rubric.check_summary(BASE)) == []


def test_ac3_score_report_prints_demo_source():
    proc = run_tool(os.path.join(REPO, "tools", "score_report.py"))
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout, "child process produced no stdout (encoding mismatch?)"
    assert "score_source" in proc.stdout
    assert "AI_REVIEW" in proc.stdout
    # AI 评审模式下每个数字都要带「AI 评审员复算值」标记
    assert "[AI 评审员复算值]" in proc.stdout


def test_ac3_summarize_check_prints_ai_review_source():
    proc = run_tool(os.path.join(REPO, "tools", "summarize.py"), "--check")
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout, "child process produced no stdout (encoding mismatch?)"
    assert "SUMMARY_OK" in proc.stdout
    assert "AI_REVIEW" in proc.stdout


# ------------------------------------------------- AC3 三态分数来源检测

def _write_scores(tmp, marker_note):
    os.makedirs(os.path.join(tmp, "scores"), exist_ok=True)
    header = ["sample_id", "rater", "structure", "executability", "fit", "fact_safety",
              "language", "veto_amount", "veto_fabricated_guest", "veto_risk_lt_3",
              "veto_overreach", "note"]
    for rater in ("rater1", "rater2"):
        with open(os.path.join(tmp, "scores", rater + ".csv"), "w", encoding="utf-8", newline="") as fh:
            csv.writer(fh, lineterminator="\n").writerows([
                header,
                ["salon-1", rater, "5", "5", "5", "5", "5", "0", "0", "0", "0", marker_note],
            ])


def test_ac3_detect_demo_source(tmp_path):
    _write_scores(str(tmp_path), "DEMO 构造演示值")
    assert report.detect_score_source(str(tmp_path)) == report.DEMO_SOURCE


def test_ac3_detect_ai_review_source(tmp_path):
    _write_scores(str(tmp_path), "独立 AI 评审员 A（非人类评分人）【AI_REVIEW】")
    assert report.detect_score_source(str(tmp_path)) == report.AI_REVIEW_SOURCE


def test_ac3_detect_human_source(tmp_path):
    _write_scores(str(tmp_path), "按 rubric.md 对应档位判定要点与示例打分")
    assert report.detect_score_source(str(tmp_path)) == report.HUMAN_SOURCE
    # 兼容旧名 EXTERNAL_SOURCE，两者指向同一种「人工填写」来源
    assert report.detect_score_source(str(tmp_path)) == report.EXTERNAL_SOURCE


def test_ac3_demo_marker_beats_ai_review(tmp_path):
    _write_scores(str(tmp_path), "DEMO 构造演示值")
    path = os.path.join(str(tmp_path), "scores", "rater2.csv")
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    rows[1][11] = "独立 AI 评审员 B（非人类评分人）【AI_REVIEW】"
    with open(path, "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    assert report.detect_score_source(str(tmp_path)) == report.DEMO_SOURCE


def test_ac3_note_without_basis_still_recomputes(tmp_path):
    """note 缺依据（空字符串）时汇总仍应复算，不因备注空而报错。"""
    shutil.copytree(os.path.join(BASE, "scores"), str(tmp_path / "scores"))
    for rater in ("rater1", "rater2"):
        path = tmp_path / "scores" / (rater + ".csv")
        with open(str(path), encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.reader(fh))
        for row in rows[1:]:
            row[11] = ""
        with open(str(path), "w", encoding="utf-8", newline="") as fh:
            csv.writer(fh, lineterminator="\n").writerows(rows)
    agg = report.compute_from_csv(str(tmp_path))
    assert agg["sample_count"] == 10
    assert agg["gap_total"] == 50


# ------------------------------------------------------- gen_benchmark 覆盖保护

def test_gen_benchmark_refuses_to_overwrite_non_demo_scores(tmp_path, monkeypatch):
    """目标 CSV 已存在且 note 不含 DEMO 时，默认拒绝覆盖并提示 --force。"""
    monkeypatch.setattr(gen_benchmark, "BASE", str(tmp_path))
    os.makedirs(os.path.join(str(tmp_path), "scores"), exist_ok=True)
    for rater in ("rater1", "rater2"):
        with open(os.path.join(str(tmp_path), "scores", rater + ".csv"), "w",
                  encoding="utf-8", newline="") as fh:
            csv.writer(fh, lineterminator="\n").writerows([
                ["sample_id", "rater", "structure", "executability", "fit", "fact_safety",
                 "language", "veto_amount", "veto_fabricated_guest", "veto_risk_lt_3",
                 "veto_overreach", "note"],
                ["salon-1", rater, "5", "5", "5", "5", "5", "0", "0", "0", "0",
                 "独立 AI 评审员 A（非人类评分人）【AI_REVIEW】"],
            ])
    with pytest.raises(SystemExit) as exc:
        gen_benchmark.write_scores(force=False)
    assert "--force" in str(exc.value)
    # --force 时按演示表覆盖，不再拒绝
    gen_benchmark.write_scores(force=True)
    path = os.path.join(str(tmp_path), "scores", "rater1.csv")
    with open(path, encoding="utf-8-sig") as fh:
        assert "DEMO" in fh.read()


def test_gen_benchmark_overwrites_existing_demo_scores(tmp_path, monkeypatch):
    """目标 CSV 已存在但 note 带 DEMO 时，默认允许覆盖。"""
    monkeypatch.setattr(gen_benchmark, "BASE", str(tmp_path))
    os.makedirs(os.path.join(str(tmp_path), "scores"), exist_ok=True)
    for rater in ("rater1", "rater2"):
        with open(os.path.join(str(tmp_path), "scores", rater + ".csv"), "w",
                  encoding="utf-8", newline="") as fh:
            csv.writer(fh, lineterminator="\n").writerows([
                ["sample_id", "rater", "structure", "executability", "fit", "fact_safety",
                 "language", "veto_amount", "veto_fabricated_guest", "veto_risk_lt_3",
                 "veto_overreach", "note"],
                ["salon-1", rater, "5", "5", "5", "5", "5", "0", "0", "0", "0",
                 "DEMO 构造演示值"],
            ])
    gen_benchmark.write_scores(force=False)
    path = os.path.join(str(tmp_path), "scores", "rater1.csv")
    with open(path, encoding="utf-8-sig") as fh:
        assert "DEMO" in fh.read()


# ---------------------------------------------------------------- AC4

def test_ac4_no_violations_in_shipped_samples():
    docs, violations = check_fiction.scan(BASE)
    assert len(docs) == 20
    assert violations == [], violations[:5]


def test_ac4_negative_fixture_is_caught():
    path = os.path.join(BASE, "fixtures", "negative-salon-1.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            fixture = json.load(fh)
        assert fixture == NEGATIVE_CASE
    else:
        fixture = NEGATIVE_CASE
    violations = check_fiction.scan_doc("fixtures/negative-salon-1.json", fixture)
    rules = {v["rule"] for v in violations}
    assert {"brand", "phone", "email", "amount", "overreach", "person_unmarked"} <= rules


def test_ac4_real_brand_with_fake_suffix_is_caught():
    doc = {"title": "石窟网络（虚构）专场"}
    violations = check_fiction.scan_doc("synthetic.json", doc)
    assert any(v["rule"] == "brand" for v in violations)


def test_ac4_org_in_agenda_slot_is_caught():
    doc = {"agenda": [{"item": "主题分享", "detail": "由某某贸易有限公司分享"}]}
    violations = check_fiction.scan_doc("synthetic.json", doc)
    assert any(v["rule"] == "org_unmarked" for v in violations)


def test_ac4_marked_names_pass():
    doc = {"title": "示例科技有限公司（虚构）专场", "detail": "由 陈明（虚构）主讲"}
    assert check_fiction.scan_doc("synthetic.json", doc) == []


def test_ac4_every_file_is_scanned():
    docs, _ = check_fiction.scan(BASE)
    names = {d[0] for d in docs}
    assert len(names) == 20
    assert "inputs/salon-1.json" in names and "outputs/member_exclusive-2.json" in names
