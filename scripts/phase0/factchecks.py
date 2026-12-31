"""List reviews in the Data Commons ClaimReview feed whose claim matches a pattern.

usage: python -m scripts.phase0.factchecks FEED.json PATTERN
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


if __name__ == "__main__":
    pat = re.compile(sys.argv[2], re.IGNORECASE | re.DOTALL)
    with open(sys.argv[1]) as f:
        for r in sorted(reviews(json.load(f)), key=lambda r: r["date"] or "9"):
            if pat.search(f"{r['claim']} {re.sub(r'[-_/]', ' ', r['url'] or '')}"):
                print(json.dumps(r, ensure_ascii=False))
