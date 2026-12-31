"""Group near-identical headlines, so one syndicated story is not mistaken for many independent reports."""
from collections import defaultdict

from packages.analysis.normalise import title_key

THRESHOLD = 0.8
MIN_CHARS = 25  # shorter headlines collide by chance, so they must match exactly
_SECOND_LEVEL = {"ac", "co", "com", "edu", "gob", "gov", "net", "or", "org"}


def publisher_group(domain: str) -> str:
    p = domain.lower().split(".")
    n = 3 if len(p) > 2 and len(p[-1]) == 2 and p[-2] in _SECOND_LEVEL else 2
    return ".".join(p[-n:])


def _grams(text: str) -> frozenset[str]:
    t = text.replace(" ", "")
    return frozenset(t[i:i + 3] for i in range(max(1, len(t) - 2)))


def _long_enough(key: str) -> bool:
    dense = sum(ord(c) > 0x2E80 for c in key)  # one Chinese, Japanese or Korean character carries more meaning
    return len(key) + 2 * dense >= MIN_CHARS


def cluster(articles) -> dict[str, str]:
    """Article ID -> ID of the earliest article in its group. Articles must be in time order."""
    group, by_key, index, grams = {}, {}, defaultdict(set), {}
    for a in articles:
        key = title_key(a.title) if a.title else ""
        if not key:
            group[a.id] = a.id
            continue
        if key in by_key:
            group[a.id] = by_key[key]
            continue
        g, best, score = _grams(key), None, 0.0
        if _long_enough(key):
            shared = defaultdict(int)
            for x in g:
                for other in index[x]:
                    shared[other] += 1
            for other, n in shared.items():
                j = n / (len(g) + len(grams[other]) - n)
                if j >= THRESHOLD and j > score:
                    best, score = other, j
            grams[key] = g
            for x in g:
                index[x].add(key)
        by_key[key] = group[a.id] = by_key[best] if best else a.id
    return group
