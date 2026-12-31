"""Turn cached matches into one investigation file.

usage: python -m packages.analysis.build_case pentagon
"""
import hashlib
import json
import sys
from collections import Counter
from urllib.parse import urlsplit

from packages.analysis.countries import Countries, load
from packages.analysis.duplicates import cluster
from packages.analysis.links import build_links
from packages.analysis.measures import measure
from packages.analysis.models import Models
from packages.analysis.normalise import CACHE, HOAXES, ROOT, canonical_url
from packages.analysis.review import apply_review, write_queue
from packages.analysis.schema import Article, Country, Coverage, FactCheck, Investigation, Source
from packages.analysis.stance import Thresholds, classify
from packages.analysis.story import tell
from packages.analysis.variants import find_variants
from packages.sources.claimreview import search

CASES = {
    "pentagon": {
        "claim": "A photo shows a large explosion near the Pentagon",
        "statement": "There was an explosion near the Pentagon.",
        "places": {"the White House": r"white house|белый дом|белого дома|casa blanca|weiße[sn]? haus|白宫|白宮"},
        "fact_check_pattern": r"pentag.*expl|expl.*pentag|fake photo used in claim that the pentagon",
    },
}
GAPS = [
    "Social media and private messages are not included.",
    "Articles were found by keywords. Relevance and stance come from rules that read headlines only, and can be wrong.",
    "The rules never label an article as repeating the claim. A person must decide that.",
    "Wording groups are approximate and overlap.",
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
            publisher_date=r.get("publisher_date"), country=code, country_basis=basis, relevance="unclear", stance="unclear", confidence=0, basis="not analysed",
            decided_by="rule", needs_review=False, copy_group=short_id("a", r["url"])))
    return sorted(out, key=lambda a: (a.seen, a.id))


def analyse(articles: list[Article], statement: str, models: Models) -> None:
    """Fill in relevance, stance and copy groups. Headlines are data: they are only ever scored, never followed."""
    signals = models.signals([a.title or "" for a in articles], statement)
    for a, s in zip(articles, signals, strict=True):
        v = classify(a.title or "", s, Thresholds())
        a.relevance, a.stance, a.confidence, a.basis, a.needs_review = (
            v.relevance, v.stance, min(1, max(0, v.confidence)), v.basis, v.needs_review)
    groups = cluster(articles)
    for a in articles:
        a.copy_group = groups[a.id]


def fact_checks(case: str, pattern: str, countries: Countries) -> list[FactCheck]:
    # The pattern is part of the name, so changing it searches again instead of reusing an old answer.
    cache = CACHE / f"{case}-factchecks-{hashlib.sha256(pattern.encode()).hexdigest()[:8]}.json"
    if not cache.exists():
        found = search(CACHE / "claimreview-feed.json", pattern)
        cache.write_text(json.dumps(found, ensure_ascii=False))
    seen = {}
    for r in json.loads(cache.read_text()):
        if safe_url(r["url"]):
            seen.setdefault(short_id("f", r["url"]), r)
    return [FactCheck(id=i, url=r["url"], publisher=r["publisher"].strip(), date=r["date"],
                      country=countries.resolve(urlsplit(r["url"]).hostname)[0], rating=r["rating"], claim=r["claim"]) for i, r in seen.items()]


def main():
    case = sys.argv[1]
    cfg, hoax, countries = CASES[case], HOAXES[case], load()
    rows = [json.loads(line) for p in sorted((CACHE / case).glob("*.jsonl"))
            for line in p.read_text().split("\n") if line]
    articles = articles_from(rows, countries)
    checks = fact_checks(case, cfg["fact_check_pattern"], countries)
    analyse(articles, cfg["statement"], models := Models())
    folder = ROOT / "case-files" / case
    apply_review(articles, folder / "review.csv")
    write_queue(articles, folder / "review.csv")
    groups = {a.id: a.copy_group for a in articles}
    vectors = dict(zip([a.id for a in articles], models.embed([a.title or "" for a in articles]), strict=True))
    variants = find_variants(articles, groups, vectors, cfg["places"])
    gkg_file = CACHE / f"{case}-gkg.jsonl"
    gkg = {r["article"]: r for r in map(json.loads, gkg_file.read_text().split("\n")[:-1])} if gkg_file.exists() else {}
    relevant = [a for a in articles if a.relevance == "relevant"]
    links = build_links(relevant, groups, gkg)
    measures = measure(articles, groups, checks, len(variants))
    used = sorted({x.country for x in [*articles, *checks] if x.country})
    inv = Investigation(
        schema_version="1.2", id=case, claim=cfg["claim"], claim_lang="en", review_status="unreviewed",
        coverage=Coverage(
            sources=[Source(name="GDELT Article List", url="https://www.gdeltproject.org/", used_for="news articles"),
                     Source(name="Data Commons ClaimReview feed", url="https://datacommons.org/factcheck",
                            used_for="fact-checks")],
            window_start=hoax["start"], window_end=hoax["end"], known_gaps=GAPS, matched_rows=len(rows),
            unlocated_articles=sum(a.country is None for a in articles)),
        countries=[Country(code=c, name=countries.places[c][0], lon=countries.places[c][1],
                           lat=countries.places[c][2]) for c in used],
        articles=articles, fact_checks=checks, links=links, variants=variants, measures=measures,
        story=tell(articles, checks, links, variants, measures))
    out = folder / "investigation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(inv.model_dump_json(indent=1) + "\n")
    print(f"{out.relative_to(ROOT)}: {len(articles)} articles, {len(used)} countries, "
          f"{inv.coverage.unlocated_articles} unlocated, {len(inv.fact_checks)} fact-checks")
    print("stance", dict(Counter(a.stance for a in articles)), "| to review", sum(a.needs_review for a in articles))
    print("links", dict(Counter(x.evidence for x in links)))
    print("measures", measures.model_dump(mode="json"))


if __name__ == "__main__":
    main()
