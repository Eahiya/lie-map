"""Numbers for one investigation. Only relevant articles count."""
from collections import Counter
from datetime import UTC, date, datetime, time, timedelta

from packages.analysis.duplicates import publisher_group
from packages.analysis.schema import Measures, PeakDay, Sighting, TruthLag


def truth_lag(first_seen: datetime, fact_check: date | None) -> TruthLag | None:
    """Fact-checks have only a day, so the lag is a range. None when there is no later fact-check."""
    if fact_check is None or fact_check < first_seen.date():
        return None
    start = datetime.combine(fact_check, time(), UTC)
    hours = [max(0.0, round((t - first_seen).total_seconds() / 1800) / 2) for t in (start, start + timedelta(days=1))]
    return TruthLag(min_hours=hours[0], max_hours=hours[1], fact_check_date=fact_check)


def measure(articles, groups: dict[str, str], fact_checks, variants: int) -> Measures:
    rel = [a for a in articles if a.relevance == "relevant"]
    if not rel:
        return Measures(first_seen=None, relevant_articles=0, publishers=0, independent_publishers=0, countries=0,
                        peak_day=None, truth_lag=None, variants=0)
    first = min(rel, key=lambda a: a.seen)
    day, n = max(Counter(a.seen.date() for a in rel).items(), key=lambda x: (x[1], -x[0].toordinal()))
    leaders: dict[str, str] = {}
    for a in sorted(rel, key=lambda a: a.seen):
        leaders.setdefault(groups[a.id], publisher_group(a.publisher))
    dated = [f.date for f in fact_checks if f.date]
    return Measures(
        first_seen=Sighting(article_id=first.id, at=first.seen), relevant_articles=len(rel),
        publishers=len({publisher_group(a.publisher) for a in rel}), independent_publishers=len(set(leaders.values())),
        countries=len({a.country for a in rel if a.country}), peak_day=PeakDay(day=day, articles=n),
        truth_lag=truth_lag(first.seen, min(dated, default=None)), variants=variants)
