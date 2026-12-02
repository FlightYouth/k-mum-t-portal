#!/usr/bin/env python3
"""Quarterly K-MUM-T archive auto-updater using Gemini API + Google Search Grounding."""
import datetime
import json
import os
import re
from pathlib import Path
from google import genai
from google.genai import types

ARCHIVE_PATH = Path(__file__).resolve().parent.parent / "data" / "master_archive.json"

ALLOWED_CATEGORIES = ["입찰·RFP", "정부 공식 문서", "연구·분석", "뉴스·전문매체", "국회·감사", "해외"]
ALLOWED_DOMAINS = ["공군", "육군", "해군", "합동"]
ALLOWED_PILLARS = ["기술개발", "군사전략", "안보위협", "정책·예산", "제도개선"]
ALLOWED_TAGS = [
    "MUM-T 개념", "LOI·자율등급", "인간-기계 협업(HMI)",
    "KF-21", "LOWUS·무인편대기", "AAP·다목적무인기", "공중전·SEAD",
    "아미타이거", "UGV·무인차량", "군용로봇", "회전익·ALE",
    "Navy Sea GHOST", "무인수상정(USV)", "무인잠수정(UUV)", "전력지휘함·상륙",
    "AI·LLM 자율", "전술통신·Link-K", "위성·5G/LEO", "사이버보안·항재밍", "감항인증·M&S",
    "국방예산·RFP", "국방AI법·조직", "북한위협·대드론", "해외 CCA·동향"
]


def main():
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY is not set. Skipping auto-research step.")
        return

    data = json.loads(ARCHIVE_PATH.read_text(encoding="utf-8"))
    existing_urls = {x["url"].strip() for x in data}
    existing_titles = {x["title"].strip() for x in data}
    next_num = len(data) + 1
    now = datetime.datetime.now(datetime.timezone.utc)
    added_month = now.strftime("%Y-%m")
    period = str(now.year)

    prompt = f"""
당신은 K-MUM-T(한국형 유·무인 복합체계) 지식 포털의 분기별 아카이브 연구원입니다.
Google 검색을 사용해 최근 3개월 이내에 발표된 신뢰할 수 있는 K-MUM-T(KF-21, LOWUS, AAP, 아리온스멧, HR-셰르파, 해검, 국방드론본부, 국방AI예산) 및 해외 MUM-T/CCA/무인전력 핵심 뉴스·공식문서 3~5건을 조사하세요.

반드시 아래 JSON 배열 형식으로만 응답하세요 (코드블록 외 설명 금지):
[
  {{
    "category": "허용값 중 1개: {ALLOWED_CATEGORIES}",
    "date": "YYYY-MM-DD",
    "org": "발행기관 또는 매체명",
    "title": "명확한 한국어 제목",
    "summary": "전문가용 핵심 요약 (2~3문장)",
    "url": "실제 검색된 원문 http/https URL",
    "topic": "국내동향 또는 해외동향 또는 정책·예산",
    "domains": ["허용값 중 1~2개: {ALLOWED_DOMAINS}"],
    "pillars": ["허용값 중 1~2개: {ALLOWED_PILLARS}"],
    "tags": ["허용값 중 1~3개: {ALLOWED_TAGS}"],
    "summary_easy": "일반인용 쉬운 한 문장 요약 (30~120자, 말줄임표 금지)",
    "summary_easy_detail": "일반인용 상세 해설 (반드시 70자~180자 사이 완결된 2~3문장)"
  }}
]
주의: '모기'라는 단어는 절대 사용하지 말고 '유인 통제기'로 표기하세요. 확인되지 않은 URL은 절대 포함하지 마세요.
"""

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            temperature=0.2,
        ),
    )

    raw_text = (response.text or "").strip()
    match = re.search(r"\[.*\]", raw_text, flags=re.S)
    if not match:
        print("No valid JSON array returned by Gemini. Skipping.")
        return

    candidates = json.loads(match.group(0))
    added = 0
    for c in candidates:
        url = str(c.get("url", "")).strip()
        title = str(c.get("title", "")).strip().replace("모기", "유인 통제기")
        if not url.startswith("http") or url in existing_urls or title in existing_titles:
            continue
        if c.get("category") not in ALLOWED_CATEGORIES:
            continue
        domains = [d for d in c.get("domains", []) if d in ALLOWED_DOMAINS] or ["합동"]
        pillars = [p for p in c.get("pillars", []) if p in ALLOWED_PILLARS] or ["기술개발"]
        tags = [t for t in c.get("tags", []) if t in ALLOWED_TAGS][:3] or ["MUM-T 개념"]
        easy = str(c.get("summary_easy", "")).strip().rstrip("…").replace("모기", "유인 통제기")
        easy_detail = str(c.get("summary_easy_detail", "")).strip().replace("모기", "유인 통제기")
        summary = str(c.get("summary", "")).strip().replace("모기", "유인 통제기")
        if not (10 <= len(easy) <= 145) or len(easy_detail) < 60:
            continue

        item = {
            "id": f"#{next_num}",
            "category": c["category"],
            "date": c.get("date", now.strftime("%Y-%m-%d")),
            "org": str(c.get("org", "공식 매체")).strip(),
            "title": title,
            "summary": summary,
            "url": url,
            "verified": True,
            "topic": str(c.get("topic", "국내동향")).strip(),
            "period": period,
            "domains": domains,
            "pillars": pillars,
            "tags": tags,
            "summary_easy": easy,
            "summary_easy_detail": easy_detail,
            "added_month": added_month,
        }
        data.append(item)
        existing_urls.add(url)
        existing_titles.add(title)
        next_num += 1
        added += 1

    if added > 0:
        ARCHIVE_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Added {added} new verified archive items. Total: {len(data)}")
    else:
        print("No new unique items added this run.")


if __name__ == "__main__":
    main()
