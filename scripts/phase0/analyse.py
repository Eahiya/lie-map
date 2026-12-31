"""Summarise collected matches: duplicates, countries, dates. Writes a fixed random sample for hand-checking.

usage: python -m scripts.phase0.analyse HOAX
"""
import collections
import json
import random
import sys
from datetime import date

from packages.analysis.normalise import CACHE, HOAXES, canonical_url, title_key, url_date


def load(hoax):
    """Earliest sighting of each canonical URL, in time order."""
    best = {}
    n = 0
    for p in sorted((CACHE / hoax).glob("*.jsonl")):
        for line in p.read_text().split("\n"):
            if not line:
                continue
            r = json.loads(line)
            n += 1
            k = canonical_url(r["url"])
            if k not in best or r["seen"] < best[k]["seen"]:
                best[k] = r
    return n, sorted(best.values(), key=lambda r: r["seen"])


def country_table():
    t = {}
    for line in (CACHE / "domains-by-country-2018.txt").read_text(errors="replace").splitlines():
        c = line.split("\t")
        if len(c) >= 3:
            t[c[0].lower()] = c[2].strip()
    return t


def country(domain, table):
    parts = (domain or "").lower().split(".")
    for i in range(len(parts) - 1):  # news.bbc.co.uk -> bbc.co.uk
        if (d := ".".join(parts[i:])) in table:
            return table[d]
    return None


def main():
    hoax = sys.argv[1]
    raw, rows = load(hoax)
    table = country_table()
    for r in rows:
        r["country"] = country(r["domain"], table)
        d = url_date(r["url"])
        r["lag_days"] = (date.fromisoformat(r["seen"][:10]) - d).days if d else None
    lags = [r["lag_days"] for r in rows if r["lag_days"] is not None]
    known = [r["country"] for r in rows if r["country"]]
    titles = {title_key(r["title"]) for r in rows if r["title"]}
    print(f"== {hoax}: raw {raw}, unique URLs {len(rows)}, distinct headlines {len(titles)}, "
          f"domains {len({r['domain'] for r in rows})}")
    print(f"country known {len(known)}/{len(rows)}, countries {len(set(known))}:",
          collections.Counter(known).most_common(12))
    print("languages", collections.Counter(r["lang"] for r in rows).most_common(10))
    if lags:
        print(f"URL date vs GDELT seen: n={len(lags)} same day {sum(x == 0 for x in lags)}, "
              f"within 1 {sum(abs(x) <= 1 for x in lags)}, seen >7 days late {sum(x > 7 for x in lags)}, "
              f"URL date after seen {sum(x < -1 for x in lags)}")
    print("per day", dict(sorted(collections.Counter(r["seen"][5:10] for r in rows).items())))
    print("first 10:")
    for r in rows[:10]:
        print("  ", r["seen"], r["country"], "|", (r["title"] or "")[:90], "|", r["url"][:130])
    sample = random.Random(20261231).sample(rows, min(50, len(rows)))
    out = CACHE / f"{hoax}-sample.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sorted(sample, key=lambda r: r["seen"])))


if __name__ == "__main__":
    assert sys.argv[1] in HOAXES
    main()
