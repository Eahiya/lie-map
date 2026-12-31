"""Group headline wordings into versions and say what changed, using only what can be checked in the text."""
import re
from collections import Counter

from packages.analysis.schema import Change, Variant

MIN_SIZE = 4
MIN_LANG = 6
SEVERITY = {
    "size": r"\b(?:large|huge|massive|giant|big)\b|крупн|мощн|riesig|\bgran(?:de)?\b|大规模",
    "deaths or injuries": r"\bdead\b|\bkill|\binjur|\bdeath|погиб|muert|\btot[e]?\b",
    "attack": r"\battack|\bterror|атак|ataque|angriff|zaatakowan",
    "fire": r"\bfire\b|\bblaze\b|пожар|incendi",
}
CONSEQUENCE = {
    "market fall": r"\b(?:stocks?|markets?|wall street|s&p|dow)\b|бирж|рынк|рынок|акци|bolsa|börse|bours[ea]|borsa|tőzsd|"
                   r"giełd|χρηματιστ|bursa|berz|البورصة|بورصة|股|증시|市場|株",
}
NUMBER = re.compile(r"(?:[$€£₹]\s?)?\d[\d.,]*\s?(?:%|billion|million|trillion|bn|m\b|млрд|млн|миллиард\w*|억|亿|億|points?|点)?", re.IGNORECASE)
SHARE = 0.4  # a feature belongs to a version when at least this share of its headlines carry it


def features(titles: list[str], places: dict[str, re.Pattern]) -> dict[tuple[str, str], float]:
    n, c = len(titles), Counter()
    for t in titles:
        c.update({("severity", k) for k, p in SEVERITY.items() if re.search(p, t, re.IGNORECASE)})
        c.update({("consequence", k) for k, p in CONSEQUENCE.items() if re.search(p, t, re.IGNORECASE)})
        c.update({("place", k) for k, p in places.items() if p.search(t)})
        c.update({("number", m.strip(" .,")) for m in NUMBER.findall(t) if re.search(r"[$€£₹%]|[^\d.,\s]", m)})
    return {k: v / n for k, v in c.items()}


def remove_language(x, langs):
    """Subtract each language's average, or versions would simply be languages. Rare languages share one average."""
    import numpy as np

    x = x.copy()
    common = {lang for lang, n in Counter(langs).items() if n >= MIN_LANG}
    keys = np.array([lang if lang in common else "other" for lang in langs])
    for k in set(keys):
        x[keys == k] -= x[keys == k].mean(axis=0)
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)


def stable_groups(x, most: int = 8, agree: float = 0.6):
    """The largest number of groups that random restarts still agree on. Falls back to one group."""
    import numpy as np
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score

    for k in range(min(most, len(x) // MIN_SIZE), 1, -1):
        runs = [KMeans(k, n_init=10, random_state=seed).fit_predict(x) for seed in range(5)]
        score = np.mean([adjusted_rand_score(runs[i], runs[j]) for i in range(5) for j in range(i)])
        if score >= agree:
            return runs[0]
    return np.zeros(len(x), dtype=int)


def find_variants(articles, groups: dict[str, str], vectors: dict[str, list[float]], places: dict[str, str]) -> list[Variant]:
    """Cluster one headline per copy group, so a syndicated story cannot form a version by repetition."""
    import numpy as np

    leaders = [a for a in articles if groups[a.id] == a.id and a.title and a.relevance == "relevant"]
    if len(leaders) < 2 * MIN_SIZE:
        return []
    x = np.array([vectors[a.id] for a in leaders])
    x = remove_language(x, [a.lang for a in leaders])
    labels = stable_groups(x)
    compiled = {k: re.compile(p, re.IGNORECASE) for k, p in places.items()}
    found = []
    for lab in set(labels):
        idx = np.flatnonzero(labels == lab)
        if len(idx) < MIN_SIZE:
            continue
        centre = x[idx].mean(axis=0)
        mid = leaders[idx[int(np.argmax(x[idx] @ centre))]]
        ids = {leaders[i].id for i in idx}
        members = [a for a in articles if groups[a.id] in ids]
        found.append((min(a.seen for a in members), mid, members, features([leaders[i].title for i in idx], compiled)))
    found.sort(key=lambda f: (f[0], f[1].id))
    out = []
    for n, (seen, mid, members, feats) in enumerate(found):
        changes = []
        if n:
            base = found[0][3]
            for (kind, what), share in sorted(feats.items(), key=lambda kv: -kv[1]):
                if share >= SHARE and base.get((kind, what), 0) < SHARE / 2:
                    changes.append(Change(kind=kind, detail=f"now mentions {what}"))
            for (kind, what), share in base.items():
                if share >= SHARE and feats.get((kind, what), 0) < SHARE / 4:
                    changes.append(Change(kind=kind, detail=f"no longer mentions {what}"))
        out.append(Variant(id=f"v{n + 1}", wording=mid.title, wording_article=mid.id, lang=mid.lang, first_seen=seen,
                           articles=[a.id for a in members], changes=changes))
    return out
