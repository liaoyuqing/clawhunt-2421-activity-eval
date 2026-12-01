# -*- coding: utf-8 -*-
"""Generate the 10 fictional inputs, run them through the gateway stub, write the outputs,
then write the two DEMO score CSVs.

    python tools/gen_benchmark.py

The gateway is a deterministic local stub (tools/gateway_stub.py) standing in for S5-GW:
no network call, no outbound data. The real gateway is the integration point described in
README.md.

IMPORTANT — the score tables written by this script are DEMO data, not measurements:

    SCORES below is a hand-written, deterministic table of demonstration scores.
    It is NOT the result of two human raters scoring the 10 outputs against
    rubric.md, and it must never be presented as such. This project ships the
    scores only to demonstrate the aggregation pipeline (AC3) end to end:
    two CSVs in, one recomputed summary out.

    The order's "2 名评分人独立打分" requirement is therefore NOT fulfilled by the
    shipped files. To fulfil it, two real raters must each fill in their own CSV
    (see "如何补做真实双人评分" in evals/ops/event_plan/summary.md and
    scores-template.csv) and the summary must be recomputed from those files.

    DEMO_SCORES=True marks this mode: every generated score row carries the DEMO
    marker in its note column, so any recomputation from these CSVs prints a DEMO
    banner and can never be mistaken for a real evaluation result.

    Guard: this script will not overwrite an existing scores/rater*.csv whose note
    column carries no DEMO marker (i.e. a real AI_REVIEW or human CSV) unless it is
    explicitly run with --force. That keeps a real rating round from being replaced
    by the demonstration table by accident.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "evals", "ops", "event_plan")
sys.path.insert(0, HERE)

import gateway_stub  # noqa: E402
import rubric  # noqa: E402
from bench_samples import SAMPLES  # noqa: E402
from bench_spec import NEGATIVE_CASE  # noqa: E402


# Demo mode flag. While True, the score tables below are used as-is and every
# generated score row is stamped with the DEMO marker. Set to False only after a
# real dual-rater round has produced scores/rater1.csv and scores/rater2.csv by
# hand; this script never fabricates real ratings either way.
DEMO_SCORES = True

# Marker written into the note column of every generated score row. tools/report.py
# looks for it to decide whether a recomputed report is demo data or real ratings.
DEMO_MARKER = "DEMO"

DEMO_NOTE = "DEMO 构造演示值：非两名独立评分人实测打分，仅用于演示汇总管线"


def build_input(s):
    return {
        "sample_id": s["sample_id"],
        "feature_code": gateway_stub.FEATURE_CODE,
        "event_title": s["title"],
        "type": s["type"],
        "goal": s["goal"],
        "target_audience": s["target_audience"],
        "expected_attendees": s["expected_attendees"],
        "start_at": s["start_at"],
        "end_at": s["end_at"],
        "venue_name": s["venue_name"],
        "capacity": s["capacity"],
        "speakers": s["speakers"],
        "constraints": s["constraints"],
        "past_stats": s["past_stats"],
        "notes": "虚构样例，仅用于离线评测；输出进入 AI 复核队列，不得直接对外发送。",
    }


# DEMO score table — 构造演示分数，不是实测评分。
#
# These values are hand-authored demonstration data. They are NOT scores produced by
# two independent human raters; no rater ever filled in a rubric form for this repo.
# They are tuned so the aggregation pipeline can be exercised on realistic input:
# the second column differs from the first on 10 of the 50 dimension-sample cells —
# 6 cells by one point (counted as agreement) and 4 cells by two points (counted as
# disagreement) — so the <=1 ratio comes out at 46/50 and the gap boundary is
# exercised in both directions.
#
# Consequence: every number derived from these files (各维均分、一票否决次数、
# 分差≤1 比例 92.00%) is a 构造演示值, not an evaluation conclusion.
# 补做真实双人评分后，用真评分覆盖 scores/*.csv 并重跑 python tools/summarize.py，
# 汇总数字才具有评测意义。
#
# Order of the five dimensions: (structure, executability, fit, fact_safety, language).
SCORES = {
    "salon-1": {"rater1": [5, 5, 4, 5, 5], "rater2": [5, 4, 4, 5, 4]},
    "salon-2": {"rater1": [4, 4, 4, 4, 5], "rater2": [4, 4, 3, 4, 3]},
    "matchmaking-1": {"rater1": [5, 4, 4, 4, 4], "rater2": [4, 5, 2, 4, 4]},
    "matchmaking-2": {"rater1": [4, 4, 4, 4, 5], "rater2": [4, 3, 4, 4, 4]},
    "closed_door-1": {"rater1": [4, 4, 5, 5, 4], "rater2": [4, 4, 4, 5, 4]},
    "closed_door-2": {"rater1": [4, 3, 4, 4, 4], "rater2": [2, 3, 4, 4, 3]},
    "open_class-1": {"rater1": [5, 4, 5, 4, 4], "rater2": [4, 4, 5, 4, 4]},
    "open_class-2": {"rater1": [4, 4, 4, 4, 4], "rater2": [4, 4, 3, 4, 5]},
    "member_exclusive-1": {"rater1": [4, 4, 4, 4, 4], "rater2": [4, 2, 4, 4, 4]},
    "member_exclusive-2": {"rater1": [4, 4, 4, 4, 5], "rater2": [5, 4, 4, 4, 4]},
}

SCORE_COLUMNS = ["sample_id", "rater"] + rubric.DIM_CODES + [
    "veto_" + c for c in rubric.VETO_CODES
] + ["note"]


def write_json(path, doc):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(gateway_stub.dumps(doc))


def _existing_notes(path):
    """Return the note-column values of an existing score CSV (or [] when unreadable)."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            return [row.get("note", "") for row in csv.DictReader(fh)]
    except OSError:
        return []


def write_scores(force=False):
    out = os.path.join(BASE, "scores")
    os.makedirs(out, exist_ok=True)
    for rater in ("rater1", "rater2"):
        path = os.path.join(out, rater + ".csv")
        if not force and os.path.exists(path):
            notes = _existing_notes(path)
            if notes and not any(DEMO_MARKER in note for note in notes):
                raise SystemExit(
                    "REFUSE: %s already exists and its note column carries no %s marker.\n"
                    "Re-run with --force to overwrite it with the DEMO demonstration table."
                    % (path, DEMO_MARKER))
        with open(path, "w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh, lineterminator="\n")
            writer.writerow(SCORE_COLUMNS)
            for s in SAMPLES:
                sid = s["sample_id"]
                row = [sid, rater] + SCORES[sid][rater] + [0] * len(rubric.VETO_CODES)
                if DEMO_SCORES:
                    row.append(DEMO_NOTE)
                else:
                    row.append("按 rubric.md 对应档位判定要点与示例打分")
                writer.writerow(row)
    with open(os.path.join(BASE, "scores-template.csv"), "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(SCORE_COLUMNS)
        for rater in ("rater1", "rater2"):
            for s in SAMPLES:
                writer.writerow([s["sample_id"], rater] + [""] * (len(SCORE_COLUMNS) - 2))


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(
        description="generate inputs/outputs/fixtures and the DEMO score CSVs")
    ap.add_argument("--force", action="store_true",
                    help="overwrite existing score CSVs even when they carry no DEMO marker")
    args = ap.parse_args(argv)
    for sub in ("inputs", "outputs"):
        os.makedirs(os.path.join(BASE, sub), exist_ok=True)
    for s in SAMPLES:
        write_json(os.path.join(BASE, "inputs", s["sample_id"] + ".json"), build_input(s))
        payload = gateway_stub.request_payload(s)
        payload["sample_id"] = s["sample_id"]
        write_json(os.path.join(BASE, "outputs", s["sample_id"] + ".json"),
                   gateway_stub.generate(payload))
    write_scores(force=args.force)
    fixtures = os.path.join(BASE, "fixtures")
    os.makedirs(fixtures, exist_ok=True)
    write_json(os.path.join(fixtures, "negative-salon-1.json"), NEGATIVE_CASE)
    print("inputs: %d, outputs: %d (via gateway stub, feature_code=%s)"
          % (len(SAMPLES), len(SAMPLES), gateway_stub.FEATURE_CODE))
    print("fixtures: fixtures/negative-salon-1.json (deliberately non-compliant control)")
    print("scores: scores/rater1.csv, scores/rater2.csv, scores-template.csv")
    if DEMO_SCORES:
        print("DEMO: scores/rater1.csv and scores/rater2.csv carry the %s marker — "
              "构造演示值，非两名独立评分人实测打分" % DEMO_MARKER)
        print("DEMO: 「2 名评分人独立打分」这一项尚未完成；补做步骤见 summary.md 第 8 节")
    else:
        print("scores: DEMO marker disabled — 确认这两份 CSV 已由真人按 rubric.md 填写")
    return 0


if __name__ == "__main__":
    sys.exit(main())
