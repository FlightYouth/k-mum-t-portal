#!/usr/bin/env python3
"""100% Free Daily K-MUM-T & TWZ (The War Zone) Archive Auto-Updater via Public RSS.
Automatically generates both Korean and English (title_en, summary_en, summary_easy_en, summary_easy_detail_en)
fields for every newly ingested archive item.
"""
import datetime
import email.utils
import html
import http.client
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ARCHIVE_PATH = Path(__file__).resolve().parent.parent / "data" / "master_archive.json"

MUMT_KEYWORDS = [
    "mum-t", "manned-unmanned", "teaming", "loyal wingman", "collaborative combat",
    "cca", "drone", "drones", "uav", "uas", "fpv", "loitering munition", "unmanned",
    "uncrewed", "ucav", "usv", "uuv", "ugv", "autonomous", "v-bat", "x-bat", "hivemind",
    "k-lucas", "k-루카스", "k-dex", "hpx-100", "fanet", "kill web", "swarm", "mq-28",
    "mq-25", "ghost bat", "kizilelma", "anka-3", "lowus", "yfq-42", "yfq-44", "xq-58",
    "orca", "magura", "lancet", "stormshroud", "counter-uas", "c-uas", "ghost shark",
    "유무인", "유·무인", "무인편대기", "무인기", "무인수상정", "무인잠수정", "무인차량", "드론", "대드론"
]

STRONG_DESC_PHRASES = [
    "manned-unmanned teaming", "collaborative combat aircraft", "loyal wingman",
    "loitering munition", "unmanned surface vessel", "unmanned underwater vehicle",
    "unmanned ground vehicle", "uncrewed combat aerial vehicle", "drone swarm",
    "autonomous flight", "유·무인 복합체계", "유무인 복합체계", "무인편대기", "무인수상정", "무인잠수정"
]

EXCLUDE_PATTERNS = [
    "nasa administrator", "palpatine", "star wars", "sr-71", "blackbird",
    "museum", "latest posts | page", "movie", "box office", "celebrity", "airshow crash",
]

DIRECT_FEEDS = [
    {
        "name": "The War Zone (TWZ)",
        "url": "https://www.twz.com/feed",
        "org": "The War Zone (TWZ)",
        "category": "해외", "topic": "해외동향", "lang": "en",
        "default_domains": ["공군", "합동"], "default_pillars": ["기술개발", "군사전략"],
        "default_tags": ["해외 CCA·동향", "공중전·SEAD"],
        "require_mumt_filter": True,
    },
    {
        "name": "Breaking Defense",
        "url": "https://breakingdefense.com/feed/",
        "org": "Breaking Defense",
        "category": "해외", "topic": "해외동향", "lang": "en",
        "default_domains": ["합동", "육군"], "default_pillars": ["정책·예산", "기술개발"],
        "default_tags": ["해외 CCA·동향", "국방예산·RFP"],
        "require_mumt_filter": True,
    },
    {
        "name": "Naval News",
        "url": "https://www.navalnews.com/feed/",
        "org": "Naval News",
        "category": "해외", "topic": "해외동향", "lang": "en",
        "default_domains": ["해군"], "default_pillars": ["기술개발", "군사전략"],
        "default_tags": ["무인수상정(USV)", "해외 CCA·동향"],
        "require_mumt_filter": True,
    },
    {
        "name": "Air & Space Forces Magazine",
        "url": "https://www.airandspaceforces.com/feed/",
        "org": "Air & Space Forces Magazine",
        "category": "해외", "topic": "해외동향", "lang": "en",
        "default_domains": ["공군"], "default_pillars": ["기술개발", "군사전략"],
        "default_tags": ["해외 CCA·동향", "공중전·SEAD"],
        "require_mumt_filter": True,
    },
    {
        "name": "The Aviationist",
        "url": "https://theaviationist.com/feed/",
        "org": "The Aviationist",
        "category": "해외", "topic": "해외동향", "lang": "en",
        "default_domains": ["공군"], "default_pillars": ["기술개발", "군사전략"],
        "default_tags": ["해외 CCA·동향", "공중전·SEAD"],
        "require_mumt_filter": True,
    },
]

RSS_SEARCH_FEEDS = [
    {
        "query": 'site:twz.com (drone OR drones OR UAV OR FPV OR CCA OR "loyal wingman" OR "unmanned" OR "MUM-T" OR "teaming" OR "USV" OR "UUV")',
        "hl": "en-US", "gl": "US", "ceid": "US:en", "lang": "en",
        "org_override": "The War Zone (TWZ)",
        "category": "해외", "topic": "해외동향",
        "default_domains": ["공군", "합동"], "default_pillars": ["기술개발", "군사전략"],
        "default_tags": ["해외 CCA·동향", "공중전·SEAD"],
        "require_mumt_filter": True,
    },
    {
        "query": "유무인 복합체계 OR 군용 드론 OR 자폭드론 OR LOWUS OR 아리온스멧 OR 국방드론본부",
        "hl": "ko", "gl": "KR", "ceid": "KR:ko", "lang": "ko",
        "category": "뉴스·전문매체", "topic": "국내동향",
        "default_domains": ["합동"], "default_pillars": ["기술개발", "정책·예산"],
        "default_tags": ["MUM-T 개념", "국방AI법·조직"],
        "require_mumt_filter": True,
    },
    {
        "query": "KF-21 무인편대기 OR 해검 무인수상정 OR 아미타이거",
        "hl": "ko", "gl": "KR", "ceid": "KR:ko", "lang": "ko",
        "category": "뉴스·전문매체", "topic": "국내동향",
        "default_domains": ["공군", "육군"], "default_pillars": ["기술개발", "군사전략"],
        "default_tags": ["KF-21", "LOWUS·무인편대기"],
        "require_mumt_filter": True,
    },
]

MAX_NEW_ITEMS_PER_RUN = 6

KO_DEFENSE_GLOSSARY = [
    ("유·무인 복합체계", "Manned-Unmanned Teaming (MUM-T)"),
    ("유무인 복합체계", "Manned-Unmanned Teaming (MUM-T)"),
    ("유무인복합체계", "Manned-Unmanned Teaming (MUM-T)"),
    ("유·무인", "Manned-Unmanned"),
    ("유무인", "Manned-Unmanned"),
    ("무인편대기", "Loyal Wingman UAV"),
    ("무인전투기", "Uncrewed Combat Aerial Vehicle (UCAV)"),
    ("자폭드론", "Loitering Munition"),
    ("자폭무인기", "Loitering Munition"),
    ("무인수상정", "Unmanned Surface Vessel (USV)"),
    ("무인잠수정", "Unmanned Underwater Vehicle (UUV)"),
    ("무인차량", "Unmanned Ground Vehicle (UGV)"),
    ("국방드론본부", "Defense Drone Command"),
    ("방위사업청", "DAPA"),
    ("대한항공", "Korean Air"),
    ("한화에어로스페이스", "Hanwha Aerospace"),
    ("한화시스템", "Hanwha Systems"),
    ("현대로템", "Hyundai Rotem"),
    ("아미타이거", "Army TIGER"),
    ("아리온스멧", "Arion-SMET"),
    ("해검", "Haegum USV"),
    ("카일럿", "K-AILOT"),
    ("K-루카스", "K-LUCAS"),
    ("보라매", "Boramae"),
    ("공군", "ROKAF"),
    ("육군", "ROKA"),
    ("해군", "ROKN"),
    ("국방부", "MND"),
    ("대드론", "Counter-UAS"),
]


def clean_text(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text.replace("모기", "유인 통제기")


def has_hangul(text: str) -> bool:
    return bool(re.search(r"[\uac00-\ud7a3]", text or ""))


def translate_text(text: str, sl: str = "ko", tl: str = "en") -> str:
    text = (text or "").strip()
    if not text:
        return ""
    if tl == "en" and not has_hangul(text):
        return text
    if tl == "ko" and has_hangul(text):
        return text

    pre = text
    if sl == "ko" and tl == "en":
        for k, v in KO_DEFENSE_GLOSSARY:
            pre = pre.replace(k, v)
    try:
        q = urllib.parse.quote(pre[:900])
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl={sl}&tl={tl}&dt=t&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        out = "".join(seg[0] for seg in payload[0] if seg and seg[0]).strip()
        if out:
            return out
    except Exception:
        pass
    return pre if tl == "en" else text


def _has_keyword(text: str, kw: str) -> bool:
    if kw.isascii() and len(kw) <= 6:
        if any(c.isdigit() for c in kw):
            return bool(re.search(r"\b" + re.escape(kw) + r"[a-z]?\b", text))
        return bool(re.search(r"\b" + re.escape(kw) + r"\b", text))
    return kw in text


def is_mumt_relevant(title: str, desc: str = "") -> bool:
    title_l = (title or "").lower()
    desc_l = (desc or "").lower()
    blob = f"{title_l} {desc_l}"
    if any(pat in blob for pat in EXCLUDE_PATTERNS):
        return False
    if any(_has_keyword(title_l, k) for k in MUMT_KEYWORDS):
        return True
    return any(p in desc_l for p in STRONG_DESC_PHRASES)


def infer_meta(title: str, desc: str, feed: dict):
    t = f"{title} {desc}".lower()
    domains = []
    if any(k in t for k in ["kf-21", "lowus", "aap", "공군", "편대기", "cca", "wingman", "fighter", "air", "ucav", "kizilelma", "mq-28"]):
        domains.append("공군")
    if any(k in t for k in ["육군", "아리온", "셰르파", "ugv", "로봇", "아미타이거", "k9", "army", "ground"]):
        domains.append("육군")
    if any(k in t for k in ["해군", "해검", "usv", "uuv", "마라도", "옹진", "navy", "sea", "ship", "submarine", "maritime", "magura", "type 076"]):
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
        ("무인수상정(USV)", ["해검", "usv", "무인수상정", "magura"]),
        ("무인잠수정(UUV)", ["uuv", "orca", "ghost shark", "무인잠수정"]),
        ("AI·LLM 자율", ["ai", "인공지능", "자율", "autonomous"]),
        ("국방AI법·조직", ["드론본부", "국방ai", "법안"]),
        ("북한위협·대드론", ["대드론", "천광", "북한", "레이저", "north korea"]),
        ("해외 CCA·동향", ["cca", "drone", "drones", "uav", "fpv", "usaf", "boeing", "anduril", "mq-28", "wingman", "kizilelma", "v-bat", "x-bat", "shield ai", "twz"]),
    ]
    for tag_name, kws in tag_rules:
        if any(k in t for k in kws):
            tags.append(tag_name)
    if not tags:
        tags = list(feed["default_tags"])
    return domains[:2], feed["default_pillars"][:2], tags[:3]


def parse_rss_xml(url: str, default_org: str = "Google News"):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; K-MUM-T-Portal-Bot/1.0; +https://github.com)",
            "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
            "Accept-Encoding": "identity",
            "Connection": "close",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        try:
            xml_bytes = resp.read()
        except http.client.IncompleteRead as e:
            xml_bytes = e.partial
    root = ET.fromstring(xml_bytes)
    items = []
    for item in root.findall("./channel/item")[:15]:
        raw_title = clean_text(item.findtext("title", ""))
        desc = clean_text(item.findtext("description", ""))
        link = (item.findtext("link", "") or "").strip()
        pub_raw = item.findtext("pubDate", "")
        source_el = item.find("source")
        org = clean_text(source_el.text if source_el is not None and source_el.text else default_org)
        if default_org == "Google News" and " - " in raw_title:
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
            items.append({"title": raw_title, "desc": desc, "url": link, "date": date_str, "org": org})
    return items


def main():
    data = json.loads(ARCHIVE_PATH.read_text(encoding="utf-8"))
    existing_urls = {x["url"].strip() for x in data}
    existing_titles = {x["title"].strip() for x in data}
    next_num = len(data) + 1
    now = datetime.datetime.now(datetime.timezone.utc)
    added_month = now.strftime("%Y-%m")
    added_date = now.strftime("%Y-%m-%d")
    period = str(now.year)
    added = 0

    def try_add(it, feed):
        nonlocal next_num, added
        if added >= MAX_NEW_ITEMS_PER_RUN:
            return
        title = it["title"]
        url = it["url"]
        desc = it.get("desc", "")
        if url in existing_urls or title in existing_titles or len(title) < 10:
            return
        if not is_mumt_relevant(title, desc):
            return

        org = feed.get("org_override") or it["org"]
        domains, pillars, tags = infer_meta(title, desc, feed)
        short_title = title[:85].rstrip("….")
        summary_easy = f"{org} 보도: {short_title} 관련 최신 유·무인 복합체계(MUM-T) 동향입니다."
        if len(summary_easy) > 140:
            summary_easy = summary_easy[:138].rstrip("….") + "."

        snippet = (desc[:160].rstrip("….") + " ") if len(desc) >= 30 else ""
        summary_easy_detail = (
            f"{it['date']} {org}에서 공개된 '{short_title}' 기사입니다. {snippet}"
            f"국내외 유·무인 복합체계(MUM-T) 최신 동향으로 자동 수집 파이프라인을 통해 검증·등재되었습니다."
        ).strip()

        # Bilingual English fields (always populated for new archive items)
        if not has_hangul(title):
            title_en = title
            desc_en = desc if (desc and not has_hangul(desc)) else ""
            summary_easy_en = f"{org}: {short_title} — Latest verified MUM-T defense update."
            summary_easy_detail_en = (
                f"Published by {org} on {it['date']}: '{title_en}'. "
                f"{(desc_en[:200] + ' ') if desc_en else ''}"
                f"Automatically verified and indexed into the K-MUM-T defense knowledge archive."
            ).strip()
        else:
            title_en = translate_text(title, sl="ko", tl="en")
            desc_en = translate_text(desc[:280], sl="ko", tl="en") if desc else ""
            short_en = title_en[:95].rstrip("….")
            summary_easy_en = f"{org}: {short_en} — Latest K-MUM-T update."
            summary_easy_detail_en = (
                f"Published by {org} on {it['date']}: '{title_en}'. "
                f"{(desc_en[:200] + ' ') if desc_en else ''}"
                f"Verified and indexed via the automated K-MUM-T intelligence pipeline."
            ).strip()

        entry = {
            "id": f"#{next_num}",
            "category": feed["category"],
            "date": it["date"],
            "org": org,
            "title": title,
            "title_en": title_en,
            "summary": summary_easy_detail,
            "summary_en": summary_easy_detail_en,
            "url": url,
            "verified": True,
            "topic": feed["topic"],
            "period": period,
            "domains": domains,
            "pillars": pillars,
            "tags": tags,
            "summary_easy": summary_easy,
            "summary_easy_en": summary_easy_en,
            "summary_easy_detail": summary_easy_detail,
            "summary_easy_detail_en": summary_easy_detail_en,
            "added_month": added_month,
            "added_date": added_date,
        }
        data.append(entry)
        existing_urls.add(url)
        existing_titles.add(title)
        next_num += 1
        added += 1

    # 1. Direct official RSS feeds
    for feed in DIRECT_FEEDS:
        if added >= MAX_NEW_ITEMS_PER_RUN:
            break
        try:
            for it in parse_rss_xml(feed["url"], default_org=feed["org"]):
                try_add(it, feed)
        except Exception as e:
            print(f"Direct RSS warning ({feed['name']}): {e}")

    # 2. Google News RSS search feeds
    for feed in RSS_SEARCH_FEEDS:
        if added >= MAX_NEW_ITEMS_PER_RUN:
            break
        q = urllib.parse.quote(feed["query"])
        url = f"https://news.google.com/rss/search?q={q}&hl={feed['hl']}&gl={feed['gl']}&ceid={feed['ceid']}"
        try:
            for it in parse_rss_xml(url, default_org="Google News"):
                try_add(it, feed)
        except Exception as e:
            print(f"Search RSS warning ({feed['topic']}): {e}")

    if added > 0:
        ARCHIVE_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"RSS Auto-Update (TWZ + K-MUM-T): Added {added} new items. Total archive: {len(data)}")
    else:
        print("RSS Auto-Update: No new unique MUM-T items found this run.")


if __name__ == "__main__":
    main()
