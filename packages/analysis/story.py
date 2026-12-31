"""A short summary from templates. Every sentence carries the IDs of the sources behind it."""
from packages.analysis.schema import Sentence


def plural(n: int, word: str) -> str:
    return f"{n:,} {word}" if n == 1 else f"{n:,} {word}s"


def tell(articles, checks, links, variants, m) -> list[Sentence]:
    if not m.first_seen:
        return []
    by_id = {a.id: a for a in articles}
    rel = [a for a in articles if a.relevance == "relevant"]
    first = by_id[m.first_seen.article_id]
    out = [Sentence(text=f"First seen in our sources on {first.seen:%d %B %Y at %H:%M} UTC, at {first.publisher}.",
                    source_ids=[first.id])]
    peak = [a.id for a in rel if a.seen.date() == m.peak_day.day]
    out.append(Sentence(text=f"Coverage peaked on {m.peak_day.day:%d %B %Y}, with {plural(len(peak), 'article')}.",
                        source_ids=peak))
    debunks = [a.id for a in rel if a.stance == "questions-or-debunks"]
    if debunks:
        out.append(Sentence(text=f"{len(debunks):,} of {plural(len(rel), 'relevant article')} questioned or debunked the claim, "
                                 "according to our headline rules.", source_ids=debunks))
    dated = sorted((c for c in checks if c.date), key=lambda c: (c.date, c.id))
    if dated:
        c = dated[0]
        out.append(Sentence(text=f"The earliest dated fact-check we found is from {c.publisher}, on {c.date:%d %B %Y}.",
                            source_ids=[c.id]))
    linked = {x.target_article for x in links if x.evidence == "hyperlink"}
    if linked:
        out.append(Sentence(text=f"{plural(len(linked), 'article')} linked to another article in this set.",
                            source_ids=sorted(linked)))
    return check(out, {a.id for a in articles} | {c.id for c in checks})


def check(story: list[Sentence], known: set[str]) -> list[Sentence]:
    """Drop any sentence that cites nothing or cites an unknown source. Applies to templates and to any future LLM."""
    return [s for s in story if s.source_ids and set(s.source_ids) <= known]
