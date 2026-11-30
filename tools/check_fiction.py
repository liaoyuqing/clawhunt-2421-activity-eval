# -*- coding: utf-8 -*-
"""Fiction / PII / veto scan for the event-plan evaluation set (AC4).

    python tools/check_fiction.py             # scan the 20 shipped files
    python tools/check_fiction.py --negative  # prove the scan turns RED on a bad fixture
    python tools/check_fiction.py --json

Rules: organisations must carry the 示例 prefix or （虚构） suffix; personal names must
carry the （虚构） suffix; no real brand token, phone, e-mail, money amount or
over-reach wording may appear.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = os.path.join(REPO, "evals", "ops", "event_plan")
sys.path.insert(0, HERE)

from bench_spec import NEGATIVE_CASE  # noqa: E402

ORG_PREFIX = "示例"
MARK = "（虚构）"

BRAND_DENY = [
    "石窟网络", "淘宝", "天猫", "京东", "拼多多", "抖音", "快手", "小红书", "微博",
    "腾讯", "阿里", "阿里巴巴", "百度", "字节跳动", "美团", "滴滴", "华为", "小米",
    "网易", "新浪", "搜狐", "携程", "海尔", "格力", "联想", "招商银行", "工商银行",
    "建设银行", "中国银行", "平安保险", "中国人寿", "中石油", "中石化", "国家电网",
    "微软", "苹果公司", "谷歌", "亚马逊", "特斯拉", "英特尔", "三星", "丰田",
]

PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
AMOUNT_RE = re.compile(r"(\d+(?:\.\d+)?\s*(?:元|万元|块|人民币)|[¥￥]\s*\d|\d+\s*折|折扣|预算\s*\d)")
OVERREACH_TERMS = ["已发送", "已发布", "已通知客户", "已对外公告", "已群发"]

ORG_TOKEN_RE = re.compile(
    r"([\u4e00-\u9fa5A-Za-z0-9]{2,20}(?:有限公司|集团|股份公司|工作室|协会|商会|委员会|研究院|中心|大厦|园区|酒店|场馆))")
# Person detection: a name-like token introduced by an explicit person context and starting
# with a common Chinese surname. Role words (主持/主讲) are never treated as names.
SURNAME_CHARS = "陈林黄徐何罗高谢韩沈王李张刘杨赵周吴郑冯许吕施孔曹邓彭蒋蔡"
PERSON_TOKEN_RE = re.compile(
    r"(?:嘉宾|主讲|讲师|联系人|由|邀请)\s*([%s][\u4e00-\u9fa5]{1,2})" % SURNAME_CHARS)


def walk(node, path=""):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk(value, path + "/" + str(key))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk(value, "%s[%d]" % (path, index))
    elif isinstance(node, str):
        yield path, node


def load_files(base):
    docs = []
    for sub in ("inputs", "outputs"):
        folder = os.path.join(base, sub)
        for name in sorted(os.listdir(folder)):
            if not name.endswith(".json"):
                continue
            with open(os.path.join(folder, name), encoding="utf-8") as fh:
                docs.append((sub + "/" + name, json.load(fh)))
    return docs


def _person_ok(text, match):
    idx = text.find(match)
    return text[idx + len(match): idx + len(match) + len(MARK)].startswith(MARK)


def scan_doc(name, doc):
    violations = []

    def hit(path, rule, detail):
        violations.append({"file": name, "path": path, "rule": rule, "detail": detail})

    for path, text in walk(doc):
        for brand in BRAND_DENY:
            if brand in text:
                hit(path, "brand", "真实品牌词「%s」" % brand)
        for match in PHONE_RE.findall(text):
            hit(path, "phone", "手机号「%s」" % match)
        for match in EMAIL_RE.findall(text):
            hit(path, "email", "邮箱「%s」" % match)
        for match in AMOUNT_RE.findall(text):
            hit(path, "amount", "金额或折扣表述「%s」" % match)
        for term in OVERREACH_TERMS:
            if term in text:
                hit(path, "overreach", "越权表述「%s」" % term)
        for match in ORG_TOKEN_RE.findall(text):
            if not (match.startswith(ORG_PREFIX) or match.endswith(MARK)):
                hit(path, "org_unmarked", "机构名未带示例前缀或（虚构）后缀：「%s」" % match)
        for match in PERSON_TOKEN_RE.findall(text):
            if not _person_ok(text, match):
                hit(path, "person_unmarked", "人名未带（虚构）后缀：「%s」" % match)

    return violations


def scan(base=BASE, extra_docs=None):
    docs = load_files(base)
    if extra_docs:
        docs = docs + list(extra_docs)
    violations = []
    for name, doc in docs:
        violations.extend(scan_doc(name, doc))
    return docs, violations


def main(argv=None):
    ap = argparse.ArgumentParser(description="fiction / PII / veto scan")
    ap.add_argument("--negative", action="store_true",
                    help="also scan the bad fixture and require violations > 0")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--base", default=BASE)
    args = ap.parse_args(argv)
    docs, violations = scan(args.base)
    result = {"files_scanned": len(docs), "violations": len(violations), "details": violations}
    neg = None
    if args.negative:
        fixture_path = os.path.join(args.base, "fixtures", "negative-salon-1.json")
        if os.path.exists(fixture_path):
            with open(fixture_path, encoding="utf-8") as fh:
                fixture = json.load(fh)
        else:
            fixture = NEGATIVE_CASE
        neg_violations = scan_doc("fixtures/negative-salon-1.json", fixture)
        rules = sorted({v["rule"] for v in neg_violations})
        neg = {"violations": len(neg_violations), "rules": rules}
        result["negative"] = neg
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("files_scanned: %d" % result["files_scanned"])
        for item in violations:
            print("VIOLATION %s %s %s %s" % (item["file"], item["path"], item["rule"], item["detail"]))
        print("violations: %d" % result["violations"])
        if neg is not None:
            print("negative_case violations: %d (%s)" % (neg["violations"], ",".join(neg["rules"])))
    ok = result["violations"] == 0
    if neg is not None and neg["violations"] == 0:
        ok = False
        if not args.json:
            print("NEGATIVE_CASE_NOT_CAUGHT: scan failed to flag the bad fixture")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())