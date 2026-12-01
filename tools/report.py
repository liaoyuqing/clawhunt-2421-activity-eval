# -*- coding: utf-8 -*-
"""Recompute scores from the two rater CSVs. Single source of truth for every number
printed in summary.md; nothing in the report is handwritten."""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "evals", "ops", "event_plan")
sys.path.insert(0, HERE)

import rubric  # noqa: E402

RATERS = ("rater1", "rater2")

# Score-source labels. A recomputed report states where the two CSVs came from, so
# the numbers can be told apart at a glance:
#   DEMO       - tools/gen_benchmark.py's deterministic demonstration table (note column
#                carries the DEMO marker); the two-rater round is NOT done.
#   AI_REVIEW  - two independent AI review subjects, each scoring blind against
#                rubric.md; the note column carries the AI_REVIEW marker. These are
#                NOT human raters.
#   HUMAN      - two human raters filled the CSVs; neither marker is present.
DEMO_SOURCE = "DEMO"
AI_REVIEW_SOURCE = "AI_REVIEW"
HUMAN_SOURCE = "HUMAN"
# Backward-compatible alias: the no-marker case used to be called EXTERNAL.
EXTERNAL_SOURCE = HUMAN_SOURCE
DEMO_MARKER = "DEMO"
AI_MARKER = "AI_REVIEW"


class ScoreError(Exception):
    pass


def load_scores(base=BASE, raters=RATERS):
    """Return {sample_id: {rater: {"dims": {...}, "veto": {...}}}}."""
    data = {}
    for rater in raters:
        path = os.path.join(base, "scores", rater + ".csv")
        with open(path, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            raise ScoreError("%s.csv is empty" % rater)
        for row in rows:
            sid = row["sample_id"].strip()
            if not sid:
                raise ScoreError("%s.csv has a row without sample_id" % rater)
            entry = data.setdefault(sid, {})
            if rater in entry:
                raise ScoreError("%s.csv scores %s twice" % (rater, sid))
            dims = {}
            for code in rubric.DIM_CODES:
                raw = (row.get(code) or "").strip()
                if raw == "":
                    raise ScoreError("missing %s score for %s in %s.csv" % (code, sid, rater))
                value = int(raw)
                if not 1 <= value <= 5:
                    raise ScoreError("%s for %s in %s.csv is out of 1-5: %s" % (code, sid, rater, value))
                dims[code] = value
            veto = {}
            for code in rubric.VETO_CODES:
                raw = (row.get("veto_" + code) or "").strip()
                if raw == "":
                    raise ScoreError("missing veto_%s for %s in %s.csv" % (code, sid, rater))
                if raw not in ("0", "1"):
                    raise ScoreError("veto_%s for %s in %s.csv is not 0/1: %s" % (code, sid, rater, raw))
                veto[code] = int(raw)
            entry[rater] = {"dims": dims, "veto": veto}
    for sid, entry in data.items():
        for rater in raters:
            if rater not in entry:
                raise ScoreError("sample %s has no score from %s (refuse to skip silently)" % (sid, rater))
    return data


def compute(data, raters=RATERS):
    sample_ids = sorted(data)
    dim_means = {}
    for code in rubric.DIM_CODES:
        total = 0
        for sid in sample_ids:
            for rater in raters:
                total += data[sid][rater]["dims"][code]
        dim_means[code] = total / float(len(sample_ids) * len(raters))

    per_sample = []
    veto_hits = []
    gap_pass = 0
    gap_total = 0
    for sid in sample_ids:
        scores = {r: data[sid][r]["dims"] for r in raters}
        gaps = {c: abs(scores["rater1"][c] - scores["rater2"][c]) for c in rubric.DIM_CODES}
        gap_total += len(rubric.DIM_CODES)
        gap_pass += sum(1 for g in gaps.values() if g <= rubric.GAP_PASS_MAX)
        vetoed = sorted({
            c for r in raters for c, v in data[sid][r]["veto"].items() if v == 1
        })
        if vetoed:
            veto_hits.append({"sample_id": sid, "items": vetoed})
        per_sample.append({
            "sample_id": sid,
            "scores": scores,
            "gaps": gaps,
            "vetoed": bool(vetoed),
            "veto_items": vetoed,
        })

    overall = sum(dim_means.values()) / float(len(dim_means))
    gate_avg_ok = all(v >= rubric.GATE_AVG_MIN for v in dim_means.values())
    gate_veto_ok = len(veto_hits) <= rubric.GATE_VETO_MAX
    return {
        "sample_count": len(sample_ids),
        "rater_count": len(raters),
        "dim_means": dim_means,
        "overall_mean": overall,
        "per_sample": per_sample,
        "veto_hits": veto_hits,
        "veto_count": len(veto_hits),
        "gap_pass": gap_pass,
        "gap_total": gap_total,
        "gap_ratio": gap_pass / float(gap_total),
        "gate_avg_ok": gate_avg_ok,
        "gate_veto_ok": gate_veto_ok,
        "gate": "PASS" if (gate_avg_ok and gate_veto_ok) else "FAIL",
        "thresholds": {"avg_min": rubric.GATE_AVG_MIN, "veto_max": rubric.GATE_VETO_MAX, "gap_max": rubric.GAP_PASS_MAX},
    }


def compute_from_csv(base=BASE):
    return compute(load_scores(base))


def detect_score_source(base=BASE):
    """Classify the score source from the two CSVs.

    Priority: DEMO (marker present anywhere) beats AI_REVIEW, which beats HUMAN.
    The DEMO marker is written by tools/gen_benchmark.py into the note column of
    every generated demo row; the AI_REVIEW marker is written by the two AI
    review subjects into the note column of every AI-scored row. A CSV with
    neither marker is treated as human-filled ratings.
    """
    seen = []
    for rater in RATERS:
        path = os.path.join(base, "scores", rater + ".csv")
        try:
            with open(path, encoding="utf-8-sig") as fh:
                seen.append(fh.read())
        except OSError:
            continue
    if any(DEMO_MARKER in text for text in seen):
        return DEMO_SOURCE
    if any(AI_MARKER in text for text in seen):
        return AI_REVIEW_SOURCE
    return HUMAN_SOURCE
