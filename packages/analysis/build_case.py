"""Turn cached matches into one investigation file.

usage: python -m packages.analysis.build_case pentagon
"""
import hashlib
import json
import sys
from urllib.parse import urlsplit

from packages.analysis.countries import Countries, load
from packages.analysis.normalise import CACHE, HOAXES, ROOT, canonical_url
from packages.analysis.schema import Article, Country, Coverage, FactCheck, Investigation, Source
from packages.sources.claimreview import search

CASES = {
    "pentagon": {
        "claim": "A photo shows a large explosion near the Pentagon",
        "fact_check_pattern": r"pentag.*expl|expl.*pentag",
    },
}
GAPS = [
    "Social media and private messages are not included.",
    "Articles were found by keywords in headlines and URLs. Relevance has not been reviewed.",
    "Only pages archived by GDELT are searched, and only between the dates shown.",
    "Times show when GDELT archived a page, which can be later than publication.",
    "Publisher countries come from a 2018 table with some corrections, and may be wrong.",
    "Fact-checks come from one open feed, which is incomplete.",
]


def safe_url(url: str) -> bool:
    try:
        p = urlsplit(url)
        return p.scheme in ("http", "https") and bool(p.hostname)
    except ValueError:
        return False


def short_id(prefix: str, url: str) -> str:
    return prefix + hashlib.sha256(canonical_url(url).encode()).hexdigest()[:10]


def articles_from(rows: list[dict], countries: Countries) -> list[Article]:
    first = {}
    for r in rows:
        if safe_url(r["url"]):
            k = canonical_url(r["url"])
            if k not in first or r["seen"] < first[k]["seen"]:
                first[k] = r
    out = []
    for r in first.values():
        code, basis = countries.resolve(r["domain"])
        out.append(Article(
            id=short_id("a", r["url"]), url=r["url"], title=r["title"] or None, publisher=r["domain"],
            lang=r["lang"], seen=r["seen"], seen_precision=r["seen_precision"],
            publisher_date=r.get("publisher_date"), country=code, country_basis=basis, stance="unclassified"))
    return sorted(out, key=lambda a: (a.seen, a.id))


def fact_checks(case: str, pattern: str) -> list[FactCheck]:
    cache = CACHE / f"{case}-factchecks.json"
    if not cache.exists():
        found = search(CACHE / "claimreview-feed.json", pattern)
        cache.write_text(json.dumps(found, ensure_ascii=False))
    seen = {}
    for r in json.loads(cache.read_text()):
        if safe_url(r["url"]):
            seen.setdefault(short_id("f", r["url"]), r)
    return [FactCheck(id=i, url=r["url"], publisher=r["publisher"].strip(), date=r["date"],
                      rating=r["rating"], claim=r["claim"]) for i, r in seen.items()]


def main():
    case = sys.argv[1]
    cfg, hoax, countries = CASES[case], HOAXES[case], load()
    rows = [json.loads(line) for p in sorted((CACHE / case).glob("*.jsonl"))
            for line in p.read_text().split("\n") if line]
    articles = articles_from(rows, countries)
    used = sorted({a.country for a in articles if a.country})
    inv = Investigation(
        schema_version="1.0", id=case, claim=cfg["claim"], review_status="unreviewed",
        coverage=Coverage(
            sources=[Source(name="GDELT Article List", url="https://www.gdeltproject.org/", used_for="news articles"),
                     Source(name="Data Commons ClaimReview feed", url="https://datacommons.org/factcheck",
                            used_for="fact-checks")],
            window_start=hoax["start"], window_end=hoax["end"], known_gaps=GAPS, matched_rows=len(rows),
            unlocated_articles=sum(a.country is None for a in articles)),
        countries=[Country(code=c, name=countries.places[c][0], lon=countries.places[c][1],
                           lat=countries.places[c][2]) for c in used],
        articles=articles, fact_checks=fact_checks(case, cfg["fact_check_pattern"]))
    out = ROOT / "case-files" / case / "investigation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(inv.model_dump_json(indent=1) + "\n")
    print(f"{out.relative_to(ROOT)}: {len(articles)} articles, {len(used)} countries, "
          f"{inv.coverage.unlocated_articles} unlocated, {len(inv.fact_checks)} fact-checks")


if __name__ == "__main__":
    main()
