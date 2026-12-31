"""Evidence that one report led to another. No evidence, no link: order in time is never enough."""
from packages.analysis.duplicates import publisher_group
from packages.analysis.normalise import canonical_url
from packages.analysis.schema import Link


def build_links(articles, groups: dict[str, str], gkg: dict[str, dict]) -> list[Link]:
    by_url = {canonical_url(a.url): a for a in articles}
    by_id = {a.id: a for a in articles}
    out, linked = [], set()
    for url, a in by_url.items():
        row = gkg.get(url, {})
        for u in row.get("links", []):
            src = by_url.get(u)
            if src and publisher_group(src.publisher) != publisher_group(a.publisher):
                linked.add((src.id, a.id))
                out.append(Link(source_article=src.id, source_name=None, target_article=a.id, evidence="hyperlink",
                                confidence="confirmed", detail="The page links to this article"))
        for name in row.get("credits", []):
            if name.lower().replace(" ", "")[:5] not in a.publisher.replace("-", ""):
                out.append(Link(source_article=None, source_name=name, target_article=a.id, evidence="named-credit",
                                confidence="confirmed", detail="The page's author line names this agency"))
    for a in articles:
        first = by_id.get(groups[a.id])
        if first and first.id != a.id and (first.id, a.id) not in linked \
                and publisher_group(first.publisher) != publisher_group(a.publisher):
            out.append(Link(source_article=first.id, source_name=None, target_article=a.id,
                            evidence="near-identical-text", confidence="possible",
                            detail="Same or nearly the same headline, seen later. Both may share another source"))
    return out
