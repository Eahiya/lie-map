import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from packages.analysis.build_case import articles_from, safe_url
from packages.analysis.countries import Countries
from packages.analysis.schema import SCHEMA_PATH, Article, Investigation, schema_json

C = Countries(
    table={"bbc.co.uk": "United Kingdom", "barrons.com": "China", "x.mk": "Macedonia", "spacewar.com": "Iraq"},
    places={"GB": ("United Kingdom", -2.1, 54.4), "US": ("United States", -97.0, 39.5),
            "MK": ("North Macedonia", 21.5, 41.5), "BG": ("Bulgaria", 25.1, 42.5), "CN": ("China", 106.0, 32.5)},
    overrides={"barrons.com": "US", "spacewar.com": None},
)


def test_country_uses_parent_domain_and_reports_basis():
    assert C.resolve("news.bbc.co.uk") == ("GB", "gdelt-2018")


def test_override_beats_table_and_can_mean_unknown():
    assert C.resolve("barrons.com") == ("US", "override")
    assert C.resolve("www.barrons.com") == ("US", "override")
    assert C.resolve("spacewar.com") == (None, "unknown")


def test_country_code_domain_is_fallback_but_generic_ones_are_not():
    assert C.resolve("classa.bg") == ("BG", "cctld")
    assert C.resolve("something.tv") == (None, "unknown")
    assert C.resolve("something.com") == (None, "unknown")


def test_renamed_country_is_mapped():
    assert C.resolve("x.mk") == ("MK", "gdelt-2018")


@pytest.mark.parametrize("url", ["javascript:alert(1)", "data:text/html,x", "//x.com", "", "http://"])
def test_unsafe_urls_rejected(url):
    assert not safe_url(url)


def row(url, seen, title="T"):
    return {"url": url, "title": title, "domain": "bbc.co.uk", "lang": "en", "seen": seen,
            "seen_precision": "minute", "publisher_date": None, "via": "gdelt-gal"}


def test_articles_keep_earliest_sighting_in_time_order():
    out = articles_from([row("https://bbc.co.uk/b", "2023-05-22T16:00:00Z"),
                         row("https://www.bbc.co.uk/a?utm_source=x", "2023-05-22T15:00:00Z"),
                         row("http://bbc.co.uk/a", "2023-05-22T14:31:00Z"),
                         row("javascript:alert(1)", "2023-05-22T10:00:00Z")], C)
    assert [a.seen.isoformat() for a in out] == ["2023-05-22T14:31:00+00:00", "2023-05-22T16:00:00+00:00"]
    assert {a.stance for a in out} == {"unclear"}
    assert len({a.id for a in out}) == 2


def test_article_ids_do_not_depend_on_order():
    r = [row("https://bbc.co.uk/a", "2023-05-22T15:00:00Z"), row("https://bbc.co.uk/b", "2023-05-22T16:00:00Z")]
    assert {a.id for a in articles_from(r, C)} == {a.id for a in articles_from(r[::-1], C)}


def test_schema_rejects_naive_time_and_unknown_stance():
    ok = articles_from([row("https://bbc.co.uk/a", "2023-05-22T15:00:00Z")], C)[0].model_dump()
    with pytest.raises(ValidationError):
        Article(**{**ok, "seen": "2023-05-22T15:00:00"})
    with pytest.raises(ValidationError):
        Article(**{**ok, "stance": "true"})


def test_committed_schema_matches_the_model():
    assert json.loads(SCHEMA_PATH.read_text()) == json.loads(schema_json())


def test_committed_cases_are_valid():
    cases = list(Path("case-files").glob("*/investigation.json"))
    assert cases
    for p in cases:
        inv = Investigation.model_validate_json(p.read_text())
        codes = {c.code for c in inv.countries}
        assert all(a.country in codes for a in inv.articles if a.country)
        assert len({a.id for a in inv.articles}) == len(inv.articles)
        assert all(inv.coverage.window_start <= a.seen.date() <= inv.coverage.window_end for a in inv.articles)
        ids = {a.id for a in inv.articles}
        cited = ids | {f.id for f in inv.fact_checks}
        assert all(set(x.source_ids) <= cited for x in inv.story)
        assert all(x.target_article in ids and (x.source_article in ids) != bool(x.source_name) for x in inv.links)
        assert all(x.confidence == "possible" for x in inv.links if x.evidence == "near-identical-text")
        assert not [a.id for a in inv.articles if a.stance == "repeats" and a.decided_by != "person"]


def test_shared_codes_resolve_to_the_country_not_a_small_territory():
    from packages.analysis.countries import places_from

    def f(name, pop):
        return {"properties": {"ISO_A2_EH": "AU", "NAME": name, "NAME_LONG": name, "ADMIN": name,
                               "POP_EST": pop, "LABEL_X": pop, "LABEL_Y": 0}}

    for order in ([f("Australia", 25e6), f("Ashmore Is.", 0)], [f("Ashmore Is.", 0), f("Australia", 25e6)]):
        places, names = places_from(order)
        assert places["AU"][0] == "Australia"
        assert names["Ashmore Is."] == "AU"
