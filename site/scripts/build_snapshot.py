#!/usr/bin/env python3
"""Builds site_snapshot.json and master_archive.csv from master_archive.json."""
import csv
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

FIELDNAMES = [
    "id", "category", "date", "org", "title", "summary", "summary_easy", "summary_easy_detail",
    "domains", "pillars", "tags", "url", "verified", "topic", "period", "added_month"
]

def build(data_dir: Path, mirror_csv: Path = None):
    archive_path = data_dir / "master_archive.json"
    data = json.loads(archive_path.read_text(encoding="utf-8"))

    by_category = dict(Counter(x["category"] for x in data))
    by_domain = dict(Counter(d for x in data for d in x["domains"]))
    by_pillar = dict(Counter(p for x in data for p in x["pillars"]))
    by_tag = dict(Counter(t for x in data for t in x["tags"]))
    by_year = dict(sorted(Counter(str(x["date"])[:4] for x in data).items()))
    by_added_month = dict(sorted(Counter(x["added_month"] for x in data).items()))
    latest_month = max(by_added_month.keys()) if by_added_month else ""

    snapshot = {
        "schema_version": "2.0",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_items": len(data),
        "latest_added_month": latest_month,
        "latest_month_count": by_added_month.get(latest_month, 0),
        "by_category": by_category,
        "by_domain": by_domain,
        "by_pillar": by_pillar,
        "by_tag": by_tag,
        "by_year": by_year,
        "by_added_month": by_added_month
    }

    snap_path = data_dir / "site_snapshot.json"
    snap_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")

    weekly_path = data_dir / "weekly_reports.json"
    weekly_data = json.loads(weekly_path.read_text(encoding="utf-8")) if weekly_path.exists() else []
    snapshot["weekly_count"] = len(weekly_data)
    snapshot["latest_week_id"] = weekly_data[0]["weekId"] if weekly_data else ""
    snap_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")

    bundle_js = (
        "// Auto-generated fallback bundle for local file:// preview; GitHub Pages uses fetch('./data/...')\n"
        + f"window.__KMUMT_ARCHIVE__ = {json.dumps(data, ensure_ascii=False)};\n"
        + f"window.__KMUMT_SNAPSHOT__ = {json.dumps(snapshot, ensure_ascii=False)};\n"
        + f"window.__KMUMT_WEEKLY__ = {json.dumps(weekly_data, ensure_ascii=False)};\n"
    )
    (data_dir / "archive_bundle.js").write_text(bundle_js, encoding="utf-8")

    csv_targets = [data_dir / "master_archive.csv"]
    if mirror_csv:
        csv_targets.append(mirror_csv)

    for cp in csv_targets:
        with open(cp, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()
            for row in data:
                out = {k: row.get(k, "") for k in FIELDNAMES}
                out["domains"] = "|".join(row.get("domains", []))
                out["pillars"] = "|".join(row.get("pillars", []))
                out["tags"] = "|".join(row.get("tags", []))
                writer.writerow(out)

    print(f"SNAPSHOT BUILT: {len(data)} items, {len(by_tag)}/24 tags populated, latest_month={latest_month}")
    return snapshot

if __name__ == "__main__":
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data"
    m = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    build(d, m)
