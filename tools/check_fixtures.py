# -*- coding: utf-8 -*-
"""Structure checks for the event-plan evaluation set (AC1).

    python tools/check_fixtures.py --structure          # human readable + exit code
    python tools/check_fixtures.py --structure --json   # machine readable

Exit codes: 0 = all assertions pass, 1 = assertion failed, 2 = usage/data error.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "evals", "ops", "event_plan")
sys.path.insert(0, HERE)

from bench_spec import EVENT_TYPES, TYPE_KEYS  # noqa: E402

EXPECTED_PER_TYPE = 2
REQUIRED_INPUT_FIELDS = [
    "sample_id", "feature_code", "event_title", "type", "goal", "target_audience",
    "expected_attendees", "start_at", "end_at", "venue_name", "capacity",
    "speakers", "constraints", "past_stats",
]


def load_dir(path):
    if not os.path.isdir(path):
        raise SystemExit("missing directory: %s" % path)
    files = sorted(f for f in os.listdir(path) if f.endswith(".json"))
    docs = {}
    for name in files:
        with open(os.path.join(path, name), encoding="utf-8") as fh:
            docs[name[:-5]] = json.load(fh)
    return files, docs


def check_structure(base=BASE):
    results = []

    def add(name, ok, detail):
        results.append({"check": name, "ok": bool(ok), "detail": detail})

    in_files, inputs = load_dir(os.path.join(base, "inputs"))
    out_files, outputs = load_dir(os.path.join(base, "outputs"))

    add("ac1.inputs_count", len(in_files) == 10, "inputs/*.json = %d (expect 10)" % len(in_files))
    add("ac1.outputs_count", len(out_files) == 10, "outputs/*.json = %d (expect 10)" % len(out_files))

    in_ids = set(inputs)
    out_ids = set(outputs)
    add("ac1.basename_match", in_ids == out_ids,
        "inputs-only=%s outputs-only=%s" % (sorted(in_ids - out_ids), sorted(out_ids - in_ids)))

    for key, label in EVENT_TYPES:
        got = [sid for sid, doc in inputs.items() if doc.get("type") == key]
        add("ac1.type_count.%s" % key, len(got) == EXPECTED_PER_TYPE,
            "%s (%s) = %d (expect %d): %s" % (label, key, len(got), EXPECTED_PER_TYPE, ",".join(sorted(got))))
    type_set = {doc.get("type") for doc in inputs.values()}
    add("ac1.type_enum", type_set <= set(TYPE_KEYS), "unknown types: %s" % sorted(type_set - set(TYPE_KEYS)))

    missing_fields = []
    for sid, doc in sorted(inputs.items()):
        for field in REQUIRED_INPUT_FIELDS:
            if field not in doc:
                missing_fields.append("%s.%s" % (sid, field))
                continue
            if field in ("constraints", "past_stats"):
                continue
            if doc[field] in ("", None, [], {}):
                missing_fields.append("%s.%s empty" % (sid, field))
    add("ac1.input_fields", not missing_fields, "missing/empty: %s" % missing_fields)

    bad_window = []
    for sid, doc in sorted(inputs.items()):
        from datetime import datetime
        start = datetime.fromisoformat(doc["start_at"])
        end = datetime.fromisoformat(doc["end_at"])
        if end <= start:
            bad_window.append(sid)
        if doc["capacity"] < doc["expected_attendees"]:
            bad_window.append(sid + "(capacity<expected)")
    add("ac1.time_window", not bad_window, "bad windows: %s" % bad_window)

    five = {"agenda": "agenda", "roles": "roles", "materials": "materials",
            "promotion": "promotion", "risks": "risks"}
    missing_five = []
    thin = []
    for sid, doc in sorted(outputs.items()):
        for label, key in five.items():
            if not doc.get(key):
                missing_five.append("%s.%s" % (sid, label))
        if doc.get("risks") is not None and len(doc.get("risks") or []) < 3:
            thin.append("%s risks=%d" % (sid, len(doc.get("risks") or [])))
        items = doc.get("agenda") or []
        total = sum(i.get("duration_min", 0) for i in items)
        if not items or total <= 0:
            missing_five.append("%s.agenda-empty" % sid)
    add("ac1.output_elements", not missing_five, "missing: %s" % missing_five)
    add("ac1.risk_min3", not thin, "risks<3: %s" % thin)

    step_violation = []
    for sid, doc in sorted(outputs.items()):
        for item in doc.get("agenda") or []:
            if item.get("duration_min", 0) % 15 != 0:
                step_violation.append("%s %s=%s" % (sid, item.get("item"), item.get("duration_min")))
    add("ac1.agenda_15min", not step_violation, "non-15-minute blocks: %s" % step_violation)

    mismatched = []
    for sid, doc in sorted(outputs.items()):
        src = inputs.get(sid)
        if not src:
            continue
        if doc.get("event", {}).get("event_title") != src.get("event_title"):
            mismatched.append(sid + ".title")
        if doc.get("event", {}).get("type") != src.get("type"):
            mismatched.append(sid + ".type")
    add("ac1.io_consistent", not mismatched, "title/type mismatch: %s" % mismatched)

    # JSON Schema validation of every output (S5-OPS-008 contract alignment).
    import glob
    try:
        import jsonschema
        schema_path = os.path.join(base, "schema", "output.schema.json")
        with open(schema_path, encoding="utf-8") as fh:
            schema = json.load(fh)
        broken = []
        files = sorted(glob.glob(os.path.join(base, "outputs", "*.json")))
        for path in files:
            with open(path, encoding="utf-8") as fh:
                doc = json.load(fh)
            try:
                jsonschema.validate(doc, schema)
            except jsonschema.ValidationError as exc:
                broken.append("%s: %s" % (os.path.basename(path), exc.message))
        add("ac1.schema_valid", not broken, "schema=output.schema.json files=%d invalid=%s" % (len(files), broken))
    except ImportError:
        add("ac1.schema_valid", False, "jsonschema not installed")

    return results


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="structure / fiction checks for the event-plan evaluation set")
    ap.add_argument("--structure", action="store_true", help="run the AC1 structure assertions")
    ap.add_argument("--fiction", action="store_true",
                    help="run the AC4 fiction/PII scan (default when no flag is given)")
    ap.add_argument("--negative", action="store_true",
                    help="with --fiction: also require the bad fixture to be flagged")
    ap.add_argument("--json", action="store_true", help="print JSON result")
    ap.add_argument("path", nargs="?", default=None,
                    help="optional path to evals/ops/event_plan (default: the bundled one)")
    ap.add_argument("--base", default=None)
    args, passthrough = ap.parse_known_args(argv)
    base = args.base or args.path or BASE

    if args.structure:
        results = check_structure(base)
        failed = [r for r in results if not r["ok"]]
        if args.json:
            print(json.dumps({"checks": results, "failed": len(failed)}, ensure_ascii=False, indent=2))
        else:
            for r in results:
                print("%s %-28s %s" % ("PASS" if r["ok"] else "FAIL", r["check"], r["detail"]))
            print("checks: %d, failed: %d" % (len(results), len(failed)))
        return 0 if not failed else 1

    # default mode: the fiction / PII scan promised by the proposal
    import check_fiction
    forward = ["--base", base]
    if args.negative:
        forward.append("--negative")
    if args.json:
        forward.append("--json")
    return check_fiction.main(forward)


if __name__ == "__main__":
    sys.exit(main())