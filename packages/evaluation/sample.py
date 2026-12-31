"""Draw the test headlines: a plain random sample of distinct headlines for each unseen claim.

usage: python -m packages.evaluation.sample
Refuses to run again once labels exist, so nobody can redraw until the scores look better.
"""
import csv
import json
import random

from packages.analysis.build_case import safe_url, short_id
from packages.analysis.duplicates import cluster
from packages.analysis.normalise import CACHE, canonical_url
from packages.evaluation.evaluate import TEST_CLAIMS, rules_hash
from packages.evaluation.label import FIELDS, LABELS, PAIRS

PER_CLAIM = 60
TRANSLATIONS = PAIRS.parent / "translations.json"
#: Names of private people that have nothing to do with a claim. We do not store those.
REMOVE = {"a322ad25061": "«لوشا»"}
SEED = 20230522


class Row:
    def __init__(self, r: dict):
        self.id, self.title, self.publisher, self.seen = short_id("a", r["url"]), r["title"], r["domain"], r["seen"]
        self.lang, self.url = r["lang"], r["url"]


def distinct(claim_id: str) -> list[Row]:
    rows = [json.loads(line) for p in sorted((CACHE / claim_id).glob("*.jsonl")) for line in p.read_text().split("\n") if line]
    first = {}
    for r in sorted(rows, key=lambda r: r["seen"]):
        if r["title"] and safe_url(r["url"]):
            first.setdefault(canonical_url(r["url"]), Row(r))
    articles = list(first.values())
    groups = cluster(articles)
    return [a for a in articles if groups[a.id] == a.id]


def main():
    if LABELS.exists():
        raise SystemExit(f"{LABELS} exists. The sample is fixed once labelling starts.")
    translated = json.loads(TRANSLATIONS.read_text(encoding="utf8")) if TRANSLATIONS.exists() else {}
    out, info = [], {}
    for claim_id, (claim, _) in TEST_CLAIMS.items():
        pool = distinct(claim_id)
        picked = random.Random(SEED).sample(pool, min(PER_CLAIM, len(pool)))
        info[claim_id] = {"distinct_headlines": len(pool), "sampled": len(picked)}
        out += [{"id": a.id, "claim_id": claim_id, "claim": claim, "title": a.title.replace(REMOVE.get(a.id, "\0"), "[name removed]"), "lang": a.lang, "url": a.url,
                 "publisher": a.publisher, "seen": a.seen, "translation": translated.get(a.id, "")} for a in picked]
    PAIRS.parent.mkdir(parents=True, exist_ok=True)
    with PAIRS.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    meta = {"seed": SEED, "rules_hash": rules_hash(), "claims": info}
    (PAIRS.parent / "sample.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(meta)


if __name__ == "__main__":
    main()
