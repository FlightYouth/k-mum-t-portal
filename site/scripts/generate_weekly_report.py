#!/usr/bin/env python3
"""Automated Bilingual (KO + EN) K-MUM-T Weekly Report Generator.

Reads site/data/master_archive.json and updates site/data/weekly_reports.json
with both Korean and English ('en') Insights, TOC, category links, and strategic takeaways.
Curated weeks (curated=True) are preserved untouched.
"""
import argparse
import datetime
import json
from collections import Counter
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ARCHIVE_PATH = DATA_DIR / "master_archive.json"
WEEKLY_PATH = DATA_DIR / "weekly_reports.json"

KST = datetime.timezone(datetime.timedelta(hours=9))

DEFAULT_PHOTOS = {
    "domestic": {
        "url": "https://image.newdaily.co.kr/site/data/img/2026/12/08/2026120850286_1.jpg",
        "fallback": "./assets/hero_mumt_tridomain.jpg",
        "alt": "한국형 MUM-T 국내 유·무인 복합체계 동향",
        "alt_en": "K-MUM-T Domestic Manned-Unmanned Teaming Systems",
    },
    "air": {
        "url": "./assets/media/cca_flight_ops.webp",
        "fallback": "./assets/media/multidomain_f35_cca.webp",
        "alt": "해외 공중 CCA 유·무인 협업 비행",
        "alt_en": "Global Air CCA Manned-Unmanned Flight",
    },
    "multidomain": {
        "url": "./assets/media/multidomain_f35_cca.webp",
        "fallback": "./assets/hero_mumt_tridomain.jpg",
        "alt": "다영역 유·무인 복합체계 작전",
        "alt_en": "Multi-Domain Manned-Unmanned Operations",
    },
}

OFFTOPIC_TERMS = (
    "nasa administrator", "palpatine", "star wars", "sr-71", "blackbird",
    "museum", "latest posts | page", "movie", "box office", "celebrity",
)

RELEVANCE_TERMS = (
    "mum-t", "manned-unmanned", "cca", "drone", "drones", "uav", "uas", "usv", "uuv", "ugv",
    "autonomous", "unmanned", "uncrewed", "mq-25", "mq-28", "x-bat", "v-bat", "yfq-",
    "xq-58", "ghost bat", "ghost shark", "orca", "lowus", "kf-21", "teaming", "swarm",
    "c-uas", "counter-uas", "loitering munition", "유무인", "유·무인", "무인편대기", "무인기", "드론",
)


def smart_truncate(text: str, limit: int) -> str:
    """Truncate on whitespace boundaries so words are never cut mid-word."""
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= limit:
        return cleaned
    cut = cleaned[:limit]
    if " " in cut:
        ws = cut.rsplit(" ", 1)[0].rstrip(".,;:·-—(")
        if len(ws) >= int(limit * 0.5):
            return ws + "…"
    return cut.rstrip(".,;:·-—(") + "…"


def is_offtopic_item(item: dict) -> bool:
    title = (item.get("title") or "").lower()
    return any(t in title for t in OFFTOPIC_TERMS)


def mumt_relevance_score(item: dict) -> int:
    title = (item.get("title") or "").lower()
    tags = " ".join(item.get("tags") or []).lower()
    if any(t in title for t in OFFTOPIC_TERMS):
        return -10
    score = 0
    for term in RELEVANCE_TERMS:
        if term in title:
            score += 3
        elif term in tags:
            score += 1
    return score

TAG_EN = {
    "MUM-T 개념": "MUM-T Concept", "LOI·자율등급": "LOI / Autonomy", "인간-기계 협업(HMI)": "Human-Machine Teaming (HMI)",
    "KF-21": "KF-21", "LOWUS·무인편대기": "LOWUS / Loyal Wingman", "AAP·다목적무인기": "AAP Multi-Role UAV",
    "공중전·SEAD": "Air Combat / SEAD", "아미타이거": "Army TIGER", "UGV·무인차량": "UGV", "군용로봇": "Military Robotics",
    "회전익·ALE": "Rotorcraft / ALE", "Navy Sea GHOST": "Navy Sea GHOST", "무인수상정(USV)": "USV",
    "무인잠수정(UUV)": "UUV", "전력지휘함·상륙": "Command Ship / Amphibious", "AI·LLM 자율": "AI / LLM Autonomy",
    "전술통신·Link-K": "Tactical Datalink / Link-K", "위성·5G/LEO": "SATCOM / 5G / LEO",
    "사이버보안·항재밍": "Cybersecurity / Anti-Jamming", "감항인증·M&S": "Airworthiness / M&S",
    "국방예산·RFP": "Defense Budget / RFP", "국방AI법·조직": "Defense AI Policy",
    "북한위협·대드론": "DPRK Threat / C-UAS", "해외 CCA·동향": "Global CCA Trends",
}


def iso_week_bounds(year: int, week: int):
    monday = datetime.date.fromisocalendar(year, week, 1)
    sunday = monday + datetime.timedelta(days=6)
    return monday, sunday


def format_period_label(start_d: datetime.date, end_d: datetime.date) -> str:
    if start_d.year != end_d.year:
        return f"{start_d.strftime('%Y.%m.%d')} ~ {end_d.strftime('%Y.%m.%d')}"
    return f"{start_d.strftime('%Y.%m.%d')} ~ {end_d.strftime('%m.%d')}"


def resolve_iso_week_meta(run_date: datetime.date = None, week_str: str = None) -> dict:
    """Resolve ISO 8601 week collection window (Mon-Sun) and Monday publish date."""
    if week_str:
        y_str, w_str = week_str.split("-W")
        year, week = int(y_str), int(w_str)
    else:
        base = run_date if run_date is not None else datetime.datetime.now(KST).date()
        # On Monday runs, report the just-completed Mon-Sun ISO week.
        anchor = base - datetime.timedelta(days=1) if base.weekday() == 0 else base
        iso = anchor.isocalendar()
        year, week = iso.year, iso.week
    start_d, end_d = iso_week_bounds(year, week)
    pub_d = end_d + datetime.timedelta(days=1)
    return {
        "year": year,
        "week": week,
        "weekCode": f"{year}-W{week:02d}",
        "periodStart": start_d.isoformat(),
        "periodEnd": end_d.isoformat(),
        "publishedAt": pub_d.isoformat(),
        "periodLabel": format_period_label(start_d, end_d),
    }


def ensure_iso_fields(rep: dict) -> dict:
    """Populate ISO 8601 metadata fields on existing (including curated) report dicts."""
    wid = rep.get("weekCode") or rep.get("weekId") or ""
    if "-W" in wid:
        meta = resolve_iso_week_meta(week_str=wid)
    else:
        ref = datetime.date.fromisoformat(rep["endIso"])
        meta = resolve_iso_week_meta(run_date=ref)
    rep["weekCode"] = wid or meta["weekCode"]
    rep["periodStart"] = rep.get("periodStart") or rep.get("startIso") or meta["periodStart"]
    rep["periodEnd"] = rep.get("periodEnd") or rep.get("endIso") or meta["periodEnd"]
    rep["publishedAt"] = rep.get("publishedAt") or meta["publishedAt"]
    if isinstance(rep.get("en"), dict):
        rep["en"].setdefault("weekCode", rep["weekCode"])
        rep["en"].setdefault("periodStart", rep["periodStart"])
        rep["en"].setdefault("periodEnd", rep["periodEnd"])
        rep["en"].setdefault("publishedAt", rep["publishedAt"])
    return rep


def run_iso_self_test() -> None:
    cases = [
        ("2026-12-28", "2026-W52", "2026-12-21", "2026-12-27", "2026-12-28"),
        ("2027-01-04", "2026-W53", "2026-12-28", "2027-01-03", "2027-01-04"),
        ("2027-01-11", "2027-W01", "2027-01-04", "2027-01-10", "2027-01-11"),
    ]
    for run_iso, exp_code, exp_start, exp_end, exp_pub in cases:
        got = resolve_iso_week_meta(run_date=datetime.date.fromisoformat(run_iso))
        assert (got["weekCode"], got["periodStart"], got["periodEnd"], got["publishedAt"]) == (
            exp_code, exp_start, exp_end, exp_pub
        ), f"ISO boundary mismatch for {run_iso}: {got}"
    print("ISO 8601 SELF-TEST PASSED: 3/3 boundary cases verified.")


def item_num(item: dict) -> int:
    try:
        return int(str(item.get("id", "#0")).lstrip("#"))
    except ValueError:
        return 0


def pick_links(items: list, lang: str = "ko") -> list:
    links = []
    seen = set()
    domains = {d for x in items for d in x.get("domains", [])}
    tags = {t for x in items for t in x.get("tags", [])}
    topics = {x.get("topic", "") for x in items}

    def add(label_ko, label_en, tab, sub):
        key = (tab, sub)
        if key not in seen and len(links) < 4:
            seen.add(key)
            links.append({"label": label_en if lang == "en" else label_ko, "tab": tab, "sub": sub})

    if "국내동향" in topics or "KF-21" in tags:
        add("한국형 MUM-T 로드맵 · 공군 →", "K-MUM-T · Tri-Domain Roadmap →", "domains", "air")
    if "공군" in domains:
        add("해외 동향 · 미국 →", "Global Trends · United States →", "global", "us")
    if "육군" in domains:
        add("한국형 MUM-T 로드맵 · 육군 →", "K-MUM-T · Army Roadmap →", "domains", "army")
    if "해군" in domains:
        add("한국형 MUM-T 로드맵 · 해군 →", "K-MUM-T · Navy Roadmap →", "domains", "navy")
    if "AI·LLM 자율" in tags:
        add("핵심 기술 · AI 자율 →", "Core Tech · AI Autonomy →", "tech", "ai")
    if "북한위협·대드론" in tags:
        add("정책·안보 · 대드론(C-UAS) →", "Policy & Security · C-UAS →", "policy", "cuas")
    if not links:
        add("아카이브 · 전체 검증 DB →", "Archive · Verified DB →", "archive", "db")
    return links


def build_theme_from_group(idx: int, label_ko: str, label_en: str, title_ko: str, title_en: str, items: list, photo_key: str):
    items = sorted(items, key=lambda x: (mumt_relevance_score(x), x.get("date", ""), item_num(x)), reverse=True)
    dates = sorted([x["date"] for x in items if x.get("date")])
    if dates and dates[0] == dates[-1]:
        d_ko = f"{dates[0].replace('-', '.')} · {len(items)}건"
        d_en = f"{dates[0].replace('-', '.')} · {len(items)} items"
    elif dates:
        end_part = dates[-1].replace('-', '.') if dates[0][:4] != dates[-1][:4] else dates[-1][5:].replace('-', '.')
        d_ko = f"{dates[0].replace('-', '.')} ~ {end_part} · {len(items)}건"
        d_en = f"{dates[0].replace('-', '.')} ~ {end_part} · {len(items)} items"
    else:
        d_ko = f"{len(items)}건"
        d_en = f"{len(items)} items"

    pts_ko, pts_en = [], []
    for x in items[:3]:
        org = x.get("org", "Source")
        cid = x.get("id", "")
        pts_ko.append(f"<strong>{org} ({cid})</strong>: {x.get('title', '').strip()} — {x.get('summary_easy', '').strip()}")
        t_en = (x.get("title_en") or x.get("title") or "").strip()
        s_en = (x.get("summary_easy_en") or x.get("summary_easy") or "").strip()
        pts_en.append(f"<strong>{org} ({cid})</strong>: {t_en} — {s_en}")

    cites = [x["id"] for x in items[:6]]
    ph = DEFAULT_PHOTOS[photo_key]
    top = items[0]
    theme_ko = {
        "num": f"INSIGHT 0{idx} · {label_ko}",
        "title": title_ko,
        "datePill": d_ko,
        "points": pts_ko,
        "links": pick_links(items, "ko"),
        "cites": cites,
        "photo": {
            "url": ph["url"], "fallback": ph["fallback"], "alt": ph["alt"],
            "cap": f"{top.get('org', '')} · {smart_truncate(top.get('title', ''), 64)} ({top.get('id', '')})",
        },
    }
    theme_en = {
        "num": f"INSIGHT 0{idx} · {label_en}",
        "title": title_en,
        "datePill": d_en,
        "points": pts_en,
        "links": pick_links(items, "en"),
        "cites": cites,
        "photo": {
            "url": ph["url"], "fallback": ph["fallback"], "alt": ph["alt_en"],
            "cap": f"{top.get('org', '')} · {smart_truncate(top.get('title_en') or top.get('title', ''), 68)} ({top.get('id', '')})",
        },
    }
    return theme_ko, theme_en


def generate_week_report(archive: list, year: int, week: int) -> dict:
    start_d, end_d = iso_week_bounds(year, week)
    start_iso = start_d.isoformat()
    end_iso = end_d.isoformat()
    week_id = f"{year}-W{week:02d}"
    period_label = format_period_label(start_d, end_d)

    week_items = [x for x in archive if x.get("date") and start_iso <= x["date"] <= end_iso and not is_offtopic_item(x)]
    if len(week_items) < 2:
        seen_ids = {x["id"] for x in week_items}
        added_items = [
            x for x in archive
            if x.get("added_date") and start_iso <= x["added_date"] <= end_iso and x["id"] not in seen_ids and not is_offtopic_item(x)
        ]
        week_items.extend(added_items)
    if not week_items:
        week_items = sorted([x for x in archive if not is_offtopic_item(x)], key=lambda x: (x.get("date", ""), item_num(x)), reverse=True)[:6]

    week_items = sorted(week_items, key=lambda x: (mumt_relevance_score(x), x.get("date", ""), item_num(x)), reverse=True)

    domestic = [x for x in week_items if x.get("topic") == "국내동향" or x.get("category") in {"입찰·RFP", "정부 공식 문서", "국회·감사", "뉴스·전문매체"}]
    air_us = [x for x in week_items if x not in domestic and ("공군" in x.get("domains", []) or "해외 CCA·동향" in x.get("tags", []))]
    other_dom = [x for x in week_items if x not in domestic and x not in air_us]

    groups = []
    if domestic:
        groups.append(("국내 한국형 MUM-T 동향", "Domestic K-MUM-T Trends", f"국내 유·무인 복합체계 주간 핵심 동향 ({len(domestic)}건)", f"Domestic K-MUM-T Weekly Developments ({len(domestic)} items)", domestic, "domestic"))
    if air_us:
        groups.append(("해외 공중 CCA · 전력 동향", "Global Air CCA & Force Trends", f"글로벌 CCA·무인전투기 실증 및 작전 운용 ({len(air_us)}건)", f"Global CCA & Uncrewed Combat Aircraft Operations ({len(air_us)} items)", air_us, "air"))
    if other_dom:
        groups.append(("지상·해양 자율 및 다영역 기술", "Land/Sea Autonomy & Multi-Domain Tech", f"육·해상 무인체계 및 핵심 기반기술 확장 ({len(other_dom)}건)", f"Land & Maritime Autonomous Systems Expansion ({len(other_dom)} items)", other_dom, "multidomain"))

    if len(groups) == 1 and len(week_items) >= 2:
        all_it = groups[0][4]
        mid = max(1, len(all_it) // 2)
        groups = [
            ("주간 핵심 동향 ①", "Weekly Highlights ①", f"유·무인 복합체계 주요 소식 ({mid}건)", f"Key MUM-T Updates ({mid} items)", all_it[:mid], "air"),
            ("주간 핵심 동향 ②", "Weekly Highlights ②", f"다영역 무인전력 및 기술 동향 ({len(all_it) - mid}건)", f"Multi-Domain Uncrewed & Tech Updates ({len(all_it) - mid} items)", all_it[mid:], "multidomain"),
        ]

    themes_ko, themes_en, toc_ko, toc_en = [], [], [], []
    for idx, (lko, len_, tko, ten, grp_items, pkey) in enumerate(groups[:3], start=1):
        grp_sorted = sorted(grp_items, key=lambda x: (mumt_relevance_score(x), x.get("date", ""), item_num(x)), reverse=True)
        th_ko, th_en = build_theme_from_group(idx, lko, len_, tko, ten, grp_sorted, pkey)
        themes_ko.append(th_ko)
        themes_en.append(th_en)
        cite_str = ", ".join(x["id"] for x in grp_sorted[:3])
        top_ko = " · ".join(smart_truncate(x.get("title", ""), 48) for x in grp_sorted[:2])
        top_en = " · ".join(smart_truncate(x.get("title_en") or x.get("title", ""), 52) for x in grp_sorted[:2])
        toc_ko.append({"num": f"Insight 0{idx}", "title": lko, "summary": f"{top_ko} ({cite_str})"})
        toc_en.append({"num": f"Insight 0{idx}", "title": len_, "summary": f"{top_en} ({cite_str})"})

    top_tags = [t for t, _ in Counter(t for x in week_items for t in x.get("tags", [])).most_common(3)]
    tag_ko = ", ".join(top_tags) if top_tags else "MUM-T 핵심 분야"
    tag_en = ", ".join(TAG_EN.get(t, t) for t in top_tags) if top_tags else "Core MUM-T Domains"

    so_what_ko = [
        {
            "warn": False,
            "title": f"🎯 {year}-{week:02d}주차 한국형 MUM-T 전략 시사점 · {tag_ko}",
            "body": f"이번 주 검증 아카이브 {len(week_items)}건(국내 {len(domestic)}건 · 해외 {len(week_items) - len(domestic)}건)은 <strong>{tag_ko}</strong> 중심의 실전·실물화 가속 흐름을 보여줍니다.",
        },
        {
            "warn": True,
            "title": "⚠️ 후속 추적 포인트 · 유·무인 상호운용성 & 신속획득",
            "body": f"수집된 최신 자료({', '.join(x['id'] for x in week_items[:4])})를 바탕으로 국내 KF-21·K-DEX 전력화와 해외 CCA 실전 교전 검증 간 기술 격차 점검이 필요합니다.",
        },
    ]
    so_what_en = [
        {
            "warn": False,
            "title": f"🎯 {year}-W{week:02d} Strategic Takeaway · {tag_en}",
            "body": f"This week's {len(week_items)} verified sources ({len(domestic)} domestic, {len(week_items) - len(domestic)} international) highlight accelerating operationalization in <strong>{tag_en}</strong>.",
        },
        {
            "warn": True,
            "title": "⚠️ Watchpoint · Manned-Unmanned Interoperability & Rapid Fielding",
            "body": f"Latest sources ({', '.join(x['id'] for x in week_items[:4])}) underscore benchmarking domestic KF-21/K-DEX fielding against live-fire overseas CCA integration.",
        },
    ]

    pub_iso = (end_d + datetime.timedelta(days=1)).isoformat()

    return {
        "weekId": week_id,
        "weekCode": week_id,
        "bannerTitle": f"{year}-{week:02d}주차 Weekly Report",
        "periodLabel": period_label,
        "startIso": start_iso,
        "endIso": end_iso,
        "periodStart": start_iso,
        "periodEnd": end_iso,
        "publishedAt": pub_iso,
        "curated": False,
        "toc": toc_ko,
        "themes": themes_ko,
        "soWhat": so_what_ko,
        "showBackfill": True,
        "en": {
            "weekCode": week_id,
            "bannerTitle": f"{year}-W{week:02d} Weekly Report",
            "periodLabel": period_label,
            "periodStart": start_iso,
            "periodEnd": end_iso,
            "publishedAt": pub_iso,
            "toc": toc_en,
            "themes": themes_en,
            "soWhat": so_what_en,
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Generate or update bilingual weekly_reports.json")
    parser.add_argument("--week", help="Target ISO week in YYYY-Www format (default: completed previous KST week on Mondays, current KST week Tue-Sun)")
    parser.add_argument("--self-test", action="store_true", help="Run ISO 8601 boundary tests and exit")
    args = parser.parse_args()

    if args.self_test:
        run_iso_self_test()
        return

    archive = json.loads(ARCHIVE_PATH.read_text(encoding="utf-8"))
    existing = json.loads(WEEKLY_PATH.read_text(encoding="utf-8")) if WEEKLY_PATH.exists() else []
    by_id = {w["weekId"]: ensure_iso_fields(w) for w in existing}

    meta = resolve_iso_week_meta(week_str=args.week if args.week else None)
    year, week = meta["year"], meta["week"]
    target_id = meta["weekCode"]
    if target_id in by_id and by_id[target_id].get("curated"):
        print(f"Weekly Report {target_id} is curated; preserving existing report.")
    else:
        rep = generate_week_report(archive, year, week)
        by_id[target_id] = rep
        print(f"Generated/updated bilingual Weekly Report {target_id} ({rep['periodStart']} ~ {rep['periodEnd']}, publishedAt={rep['publishedAt']}, {len(rep['themes'])} insights).")

    ordered = [ensure_iso_fields(w) for w in sorted(by_id.values(), key=lambda w: w["weekId"], reverse=True)]
    WEEKLY_PATH.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
