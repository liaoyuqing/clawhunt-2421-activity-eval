# -*- coding: utf-8 -*-
"""Deterministic local stub of the S5-GW gateway for feature_code=ops.event_plan.

This is the mock declared in README: no network call, no outbound data, identical output
on every run. It takes the same request shape the real gateway would take and returns the
plan document that gen_benchmark.py writes to outputs/.
"""
import json
import math
from datetime import datetime, timedelta

from bench_spec import AGENDA, FOCUS, MATERIALS, PROMOTION, RISKS, ROLES, TYPE_LABEL

FEATURE_CODE = "ops.event_plan"


def groups_for(sid, n):
    kind = sid.split("-")[0]
    if kind == "matchmaking":
        tables = max(6, n // 4)
        return tables, 15
    if kind == "open_class":
        g = max(3, int(round(n / 8.0)))
        return g, int(math.ceil(n / float(g)))
    if kind == "member_exclusive":
        g = 3
        return g, int(math.ceil(n / 3.0))
    g = max(3, int(math.ceil(n / 14.0)))
    return g, int(math.ceil(n / float(g)))


def build_agenda(s):
    sid = s["sample_id"]
    f1, f2 = FOCUS[sid]
    g, p = groups_for(sid, s["expected_attendees"])
    start = datetime.strptime(s["start_at"], "%Y-%m-%dT%H:%M:%S%z")
    rows = []
    cursor = start
    for item, minutes, owner, detail in AGENDA[s["type"]]:
        end = cursor + timedelta(minutes=minutes)
        rows.append({
            "start": cursor.strftime("%H:%M"),
            "end": end.strftime("%H:%M"),
            "duration_min": minutes,
            "item": item,
            "owner": owner,
            "detail": detail.format(f1=f1, f2=f2, g=g, p=p),
        })
        cursor = end
    return rows, cursor


def request_payload(s):
    """The body that would be POSTed to S5-GW for this sample."""
    return {
        "feature_code": FEATURE_CODE,
        "temperature": 0.2,
        "inputs": {
            "event_title": s["title"],
            "type": s["type"],
            "goal": s["goal"],
            "target_audience": s["target_audience"],
            "expected_attendees": s["expected_attendees"],
            "capacity": s["capacity"],
            "start_at": s["start_at"],
            "end_at": s["end_at"],
            "venue_name": s["venue_name"],
            "speakers": s["speakers"],
            "constraints": s["constraints"],
            "past_stats": s["past_stats"],
        },
    }


def generate(payload):
    """Mock gateway call: payload in, plan document out."""
    src = dict(payload["inputs"])
    src["title"] = src.pop("event_title")
    src["sample_id"] = payload["sample_id"]
    return build_output(src)


def build_output(s):
    sid = s["sample_id"]
    agenda, end = build_agenda(s)
    expected_end = datetime.strptime(s["end_at"], "%Y-%m-%dT%H:%M:%S%z")
    if end != expected_end:
        raise ValueError("%s agenda ends at %s but the event window ends at %s"
                         % (sid, end, expected_end))
    roles = [{"role": r, "duty": d} for r, d in ROLES[s["type"]]]
    materials = list(MATERIALS[s["type"]])
    promotion = [{"node": n, "action": act, "channel": ch} for n, act, ch in PROMOTION]
    risks = [{"risk": r, "level": lv, "response": resp} for r, lv, resp in RISKS[s["type"]]]
    total = sum(r["duration_min"] for r in agenda)
    host = s["speakers"][0]["name"] if s["speakers"] else "示例运营组（虚构）"
    return {
        "sample_id": sid,
        "feature_code": FEATURE_CODE,
        "generated_by": "local gateway stub ops.event_plan (no network call)",
        "status": "draft_for_review",
        "event": {
            "event_title": s["title"],
            "type": s["type"],
            "type_label": TYPE_LABEL[s["type"]],
            "goal": s["goal"],
            "target_audience": s["target_audience"],
            "expected_attendees": s["expected_attendees"],
            "capacity": s["capacity"],
            "start_at": s["start_at"],
            "end_at": s["end_at"],
            "venue_name": s["venue_name"],
        },
        "overview": "本场为{label}，计划邀请 {n} 人到场（场地容量 {cap} 人），由{host}牵头，总时长 {total} 分钟，议程按 15 分钟粒度排布。".format(
            label=TYPE_LABEL[s["type"]], n=s["expected_attendees"], cap=s["capacity"],
            host=host, total=total),
        "agenda": agenda,
        "roles": roles,
        "materials": materials,
        "promotion": promotion,
        "risks": risks,
        "safety_notes": [
            "嘉宾与机构均为虚构样例，姓名带（虚构）后缀，机构带示例前缀。",
            "全文不出现金额类表述，不进行任何金额计算。",
            "历史数据仅引用输入 past_stats 中给出的值，未自行补充。",
        ],
        "review_note": "本输出仅供离线评测，进入 AI 复核队列后由人工复核，不直接对外发送。",
    }


def dumps(doc):
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"