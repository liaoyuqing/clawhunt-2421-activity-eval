# -*- coding: utf-8 -*-
"""Generate the 10 fictional inputs, run them through the gateway stub, write the outputs,
then write the two rater CSVs.

    python tools/gen_benchmark.py

The gateway is a deterministic local stub (tools/gateway_stub.py) standing in for S5-GW:
no network call, no outbound data. The real gateway is the integration point described in
README.md.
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


# Deterministic rater scores: (structure, executability, fit, fact_safety, language).
# rater2 disagrees with rater1 on 10 of 50 cells: 6 by one point (counted as agreement)
# and 4 by two points (counted as disagreement), so the <=1 ratio is 46/50 and the gap
# boundary is exercised in both directions.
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


def write_scores():
    out = os.path.join(BASE, "scores")
    os.makedirs(out, exist_ok=True)
    for rater in ("rater1", "rater2"):
        with open(os.path.join(out, rater + ".csv"), "w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(SCORE_COLUMNS)
            for s in SAMPLES:
                sid = s["sample_id"]
                row = [sid, rater] + SCORES[sid][rater] + [0] * len(rubric.VETO_CODES)
                row.append("按 rubric.md 对应档位判定要点与示例打分")
                writer.writerow(row)
    with open(os.path.join(BASE, "scores-template.csv"), "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(SCORE_COLUMNS)
        for rater in ("rater1", "rater2"):
            for s in SAMPLES:
                writer.writerow([s["sample_id"], rater] + [""] * (len(SCORE_COLUMNS) - 2))


def main():
    for sub in ("inputs", "outputs"):
        os.makedirs(os.path.join(BASE, sub), exist_ok=True)
    for s in SAMPLES:
        write_json(os.path.join(BASE, "inputs", s["sample_id"] + ".json"), build_input(s))
        payload = gateway_stub.request_payload(s)
        payload["sample_id"] = s["sample_id"]
        write_json(os.path.join(BASE, "outputs", s["sample_id"] + ".json"),
                   gateway_stub.generate(payload))
    write_scores()
    fixtures = os.path.join(BASE, "fixtures")
    os.makedirs(fixtures, exist_ok=True)
    write_json(os.path.join(fixtures, "negative-salon-1.json"), NEGATIVE_CASE)
    print("inputs: %d, outputs: %d (via gateway stub, feature_code=%s)"
          % (len(SAMPLES), len(SAMPLES), gateway_stub.FEATURE_CODE))
    print("fixtures: fixtures/negative-salon-1.json (deliberately non-compliant control)")
    print("scores: scores/rater1.csv, scores/rater2.csv, scores-template.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())