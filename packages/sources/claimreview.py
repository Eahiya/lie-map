"""List reviews in the Data Commons ClaimReview feed whose claim matches a pattern.

usage: python -m packages.sources.claimreview FEED.json PATTERN
Records with no claimReviewed are skipped: most are junk pages submitted by unrelated sites.
"""
import json
import re
import sys


def reviews(feed):
    for e in feed["dataFeedElement"]:
        for i in e.get("item") or []:
            if i.get("claimReviewed"):
                a = i.get("author") or {}
                yield {"date": (i.get("datePublished") or "")[:10] or None, "publisher": a.get("name") or a.get("url"),
                       "rating": (i.get("reviewRating") or {}).get("alternateName"),
                       "claim": i["claimReviewed"].strip(), "url": i.get("url")}


def search(feed_path, pattern: str) -> list[dict]:
    pat = re.compile(pattern, re.IGNORECASE | re.DOTALL)
    with open(feed_path) as f:
        found = [r for r in reviews(json.load(f))
                 if pat.search(f"{r['claim']} {re.sub(r'[-_/]', ' ', r['url'] or '')}")]
    return sorted(found, key=lambda r: r["date"] or "9")


if __name__ == "__main__":
    for r in search(sys.argv[1], sys.argv[2]):
        print(json.dumps(r, ensure_ascii=False))
