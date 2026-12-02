#!/usr/bin/env python3
"""Automated validation gate for K-MUM-T master_archive.json (Phase 2 & Phase 6 CI/CD)."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ALLOWED_CATEGORIES = {"입찰·RFP", "정부 공식 문서", "연구·분석", "뉴스·전문매체", "국회·감사", "해외"}
ALLOWED_DOMAINS = {"공군", "육군", "해군", "합동"}
ALLOWED_PILLARS = {"기술개발", "군사전략", "안보위협", "정책·예산", "제도개선"}
ALLOWED_TAGS = {
    "MUM-T 개념", "LOI·자율등급", "인간-기계 협업(HMI)",
    "KF-21", "LOWUS·무인편대기", "AAP·다목적무인기", "공중전·SEAD",
    "아미타이거", "UGV·무인차량", "군용로봇", "회전익·ALE",
    "Navy Sea GHOST", "무인수상정(USV)", "무인잠수정(UUV)", "전력지휘함·상륙",
    "AI·LLM 자율", "전술통신·Link-K", "위성·5G/LEO", "사이버보안·항재밍", "감항인증·M&S",
    "국방예산·RFP", "국방AI법·조직", "북한위협·대드론", "해외 CCA·동향"
}
REQUIRED_KEYS = [
    "id", "category", "date", "org", "title", "summary", "url",
    "verified", "topic", "period", "domains", "pillars", "tags",
    "summary_easy", "summary_easy_detail", "added_month"
]

def validate(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, list) and len(data) > 0, "Archive must be a non-empty list"

    num_ids = [int(str(x["id"]).lstrip("#")) for x in data]
    assert num_ids == list(range(1, len(data) + 1)), "IDs must be contiguous #1..#N"

    titles = [x["title"].strip() for x in data]
    dup_t = [t for t, c in Counter(titles).items() if c > 1]
    assert not dup_t, f"Duplicate titles: {dup_t}"

    http_urls = [x["url"].strip() for x in data if x["url"].strip().startswith("http")]
    dup_u = [u for u, c in Counter(http_urls).items() if c > 1]
    assert not dup_u, f"Duplicate HTTP URLs: {dup_u}"

    for x in data:
        for k in REQUIRED_KEYS:
            assert k in x, f"{x.get('id')} missing key: {k}"
        assert x["category"] in ALLOWED_CATEGORIES, f"{x['id']} invalid category: {x['category']}"
        assert isinstance(x["domains"], list) and len(x["domains"]) >= 1, f"{x['id']} empty domains"
        assert set(x["domains"]).issubset(ALLOWED_DOMAINS), f"{x['id']} invalid domains: {x['domains']}"
        assert isinstance(x["pillars"], list) and len(x["pillars"]) >= 1, f"{x['id']} empty pillars"
        assert set(x["pillars"]).issubset(ALLOWED_PILLARS), f"{x['id']} invalid pillars: {x['pillars']}"
        assert isinstance(x["tags"], list) and 1 <= len(x["tags"]) <= 4, f"{x['id']} invalid tags count: {x['tags']}"
        assert set(x["tags"]).issubset(ALLOWED_TAGS), f"{x['id']} invalid tags: {x['tags']}"
        assert isinstance(x["summary_easy"], str) and 10 <= len(x["summary_easy"]) <= 145 and not x["summary_easy"].endswith("…"), f"{x['id']} summary_easy issue"
        assert isinstance(x["summary_easy_detail"], str) and len(x["summary_easy_detail"]) >= 60, f"{x['id']} summary_easy_detail too short"
        assert re.match(r"^\d{4}-\d{2}$", x["added_month"]), f"{x['id']} invalid added_month: {x['added_month']}"

        blob = json.dumps(x, ensure_ascii=False)
        # Check forbidden term '모기' (excluding legitimate words like '공모기간')
        cleaned = blob.replace("공모기간", "")
        assert "모기" not in cleaned, f"{x['id']} contains forbidden term '모기'"

    print(f"VALIDATION PASSED: {len(data)} items verified with zero errors.")

if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "master_archive.json"
    validate(target)
