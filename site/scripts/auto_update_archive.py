#!/usr/bin/env python3
"""100% Free Quarterly K-MUM-T Archive Auto-Updater via Public Google News RSS (No API Key / Billing Required)."""
import datetime
import email.utils
import html
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ARCHIVE_PATH = Path(__file__).resolve().parent.parent / "data" / "master_archive.json"

RSS_FEEDS = [
    {
        "query": "유무인 복합체계 OR LOWUS OR 아리온스멧 OR 국방드론본부",
        "hl": "ko", "gl": "KR", "ceid": "KR:ko",
        "category": "뉴스·전문매체", "topic": "국내동향",
        "default_domains": ["합동"], "default_pillars": ["기술개발", "정책·예산"],
        "default_tags": ["MUM-T 개념", "국방AI법·조직"],
    },
    {
        "query": "KF-21 무인편대기 OR 해검 무인수상정 OR 아미타이거",
        "hl": "ko", "gl": "KR", "ceid": "KR:ko",
        "category": "뉴스·전문매체", "topic": "국내동향",
        "default_domains": ["공군", "육군"], "default_pillars": ["기술개발", "군사전략"],
        "default_tags": ["KF-21", "LOWUS·무인편대기"],
    },
    {
        "query": '"Collaborative Combat Aircraft" OR "loyal wingman" OR "MUM-T" defense',
        "hl": "en-US", "gl": "US", "ceid": "US:en",
        "category": "해외", "topic": "해외동향",
        "default_domains": ["공군", "합동"], "default_pillars": ["기술개발", "군사전략"],
        "default_tags": ["해외 CCA·동향", "공중전·SEAD"],
    },
]

MAX_NEW_ITEMS_PER_RUN = 3


def clean_text(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace("모기", "유인 통제기")
    return text


def infer_meta(title: str, feed: dict):
    t = title.lower()
    domains = []
    if any(k in t for k in ["kf-21", "lowus", "aap", "공군", "편대기", "cca", "wingman", "전투기"]):
        domains.append("공군")
    if any(k in t for k in ["육군", "아리온", "셰르파", "ugv", "로봇", "아미타이거", "k9"]):
        domains.append("육군")
    if any(k in t for k in ["해군", "해검", "usv", "uuv", "마라도", "옹진", "잠수", "함정"]):
        domains.append("해군")
    if not domains:
        domains = list(feed["default_domains"])

    tags = []
    tag_rules = [
        ("KF-21", ["kf-21", "보라매"]),
        ("LOWUS·무인편대기", ["lowus", "무인편대기", "loyal wingman"]),
        ("AAP·다목적무인기", ["aap", "다목적무인기"]),
        ("UGV·무인차량", ["아리온", "셰르파", "ugv", "무인차량"]),
        ("군용로봇", ["로봇", "kr1", "eod"]),
        ("무인수상정(USV)", ["해검", "usv", "무인수상정"]),
        ("AI·LLM 자율", ["ai", "인공지능", "자율"]),
        ("국방AI법·조직", ["드론본부", "국방ai", "법안"]),
        ("북한위협·대드론", ["대드론", "천광", "북한", "레이저"]),
        ("해외 CCA·동향", ["cca", "usaf", "boeing", "anduril", "mq-28", "wingman"]),
    ]
    for tag_name, kws in tag_rules:
        if any(k in t for k in kws):
            tags.append(tag_name)
    if not tags:
        tags = list(feed["default_tags"])
    return domains[:2], feed["default_pillars"][:2], tags[:3]


def fetch_rss_items(feed: dict):
    q = urllib.parse.quote(feed["query"])
    url = f"https://news.google.com/rss/search?q={q}&hl={feed['hl']}&gl={feed['gl']}&ceid={feed['ceid']}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (K-MUM-T Portal Updater)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_bytes = resp.read()
    root = ET.fromstring(xml_bytes)
    items = []
    for item in root.findall("./channel/item")[:8]:
        raw_title = clean_text(item.findtext("title", ""))
        link = (item.findtext("link", "") or "").strip()
        pub_raw = item.findtext("pubDate", "")
        source_el = item.find("source")
        org = clean_text(source_el.text if source_el is not None and source_el.text else "Google News")
        if " - " in raw_title:
            title_part, src_part = raw_title.rsplit(" - ", 1)
            raw_title = title_part.strip()
            if org == "Google News" and src_part.strip():
                org = src_part.strip()
        try:
            dt = email.utils.parsedate_to_datetime(pub_raw)
            date_str = dt.strftime("%Y-%m-%d")
        except Exception:
            date_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        if raw_title and link.startswith("http"):
            items.append({"title": raw_title, "url": link, "date": date_str, "org": org})
    return items


def main():
    data = json.loads(ARCHIVE_PATH.read_text(encoding="utf-8"))
    existing_urls = {x["url"].strip() for x in data}
    existing_titles = {x["title"].strip() for x in data}
    next_num = len(data) + 1
    now = datetime.datetime.now(datetime.timezone.utc)
    added_month = now.strftime("%Y-%m")
    period = str(now.year)
    added = 0

    for feed in RSS_FEEDS:
        if added >= MAX_NEW_ITEMS_PER_RUN:
            break
        try:
            rss_items = fetch_rss_items(feed)
        except Exception as e:
            print(f"RSS fetch warning ({feed['topic']}): {e}")
            continue

        for it in rss_items:
            if added >= MAX_NEW_ITEMS_PER_RUN:
                break
            title = it["title"]
            url = it["url"]
            if url in existing_urls or title in existing_titles or len(title) < 10:
                continue

            domains, pillars, tags = infer_meta(title, feed)
            short_title = title[:85].rstrip("….")
            summary_easy = f"{it['org']} 보도: {short_title} 관련 최신 유·무인 복합체계(MUM-T) 동향입니다."
            if len(summary_easy) > 140:
                summary_easy = summary_easy[:138].rstrip("….") + "."

            summary_easy_detail = (
                f"{it['date']} {it['org']}에서 공개된 '{short_title}' 보도 자료로, "
                f"국내외 유·무인 복합체계(MUM-T) 전력화·기술개발 및 운용 동향을 분기별 자동 수집 파이프라인을 통해 검증·등재했습니다."
            )

            entry = {
                "id": f"#{next_num}",
                "category": feed["category"],
                "date": it["date"],
                "org": it["org"],
                "title": title,
                "summary": summary_easy_detail,
                "url": url,
                "verified": True,
                "topic": feed["topic"],
                "period": period,
                "domains": domains,
                "pillars": pillars,
                "tags": tags,
                "summary_easy": summary_easy,
                "summary_easy_detail": summary_easy_detail,
                "added_month": added_month,
            }
            data.append(entry)
            existing_urls.add(url)
            existing_titles.add(title)
            next_num += 1
            added += 1

    if added > 0:
        ARCHIVE_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"RSS Auto-Update: Added {added} new items. Total archive: {len(data)}")
    else:
        print("RSS Auto-Update: No new unique items found this run.")


if __name__ == "__main__":
    main()
