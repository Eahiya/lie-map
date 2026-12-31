from datetime import UTC, date, datetime

import pytest

from packages.analysis.cues import debunk_cue
from packages.analysis.duplicates import cluster, publisher_group
from packages.analysis.links import build_links
from packages.analysis.measures import measure, truth_lag
from packages.analysis.stance import Signals, Thresholds, classify

T = Thresholds()
SURE = Signals(similarity=0.9, claim_entail=0.99, claim_contradict=0.0, false_entail=0.0, about_entail=0.98)


@pytest.mark.parametrize("text", [
    "Fake image of explosion", "Imagen falsa de explosión", "Пентагон опроверг сообщения", "صورة مزيّفة لانفجار",
    "五角大楼爆炸是假的", "‘펜타곤이 폭발?’ 가짜 AI 사진", "Gefälschtes Bild", "Mast fire conspiracy theories"])
def test_debunk_cues_across_languages(text):
    assert debunk_cue(text)


@pytest.mark.parametrize("text", ["Large explosion near the Pentagon", "Coronavirus could slow 5G", "Nepal news", "5G+AI robots",
                                  "Взрыв у Пентагона", "Markets falter"])
def test_ordinary_words_are_not_cues(text):
    assert debunk_cue(text) is None


def test_model_alone_never_says_repeats():
    v = classify("Large explosion near the Pentagon", SURE, T)
    assert (v.stance, v.needs_review) == ("unclear", True)


def test_debunk_word_beats_model_agreement_with_the_claim():
    assert classify("Fake photo: large explosion near the Pentagon", SURE, T).stance == "questions-or-debunks"


def test_stance_thresholds_are_inclusive():
    at = Signals(0.9, 0.1, 0.0, T.debunk, 0.6)
    below = Signals(0.9, 0.1, 0.0, T.debunk - 0.01, 0.6)
    assert classify("Pentagon explosion", at, T).stance == "questions-or-debunks"
    assert classify("Pentagon explosion", below, T).stance == "unclear"


def test_contradiction_alone_stays_unclear():
    v = classify("5G helps hospitals", Signals(0.9, 0.0, 0.98, 0.1, 0.1), T)
    assert (v.relevance, v.stance) == ("unclear", "unclear")


def test_low_similarity_is_unrelated_even_with_a_cue():
    assert classify("Fake handbags seized", Signals(0.5, 0, 0, 0, 0), T).relevance == "unrelated"


class A:
    def __init__(self, id, title, publisher, hour, url=None, country="US", stance="unclear", relevance="relevant"):
        self.id, self.title, self.publisher, self.country = id, title, publisher, country
        self.url = url or f"https://{publisher}/{id}"
        self.seen = datetime(2023, 5, 22, hour, tzinfo=UTC)
        self.stance, self.relevance, self.copy_group = stance, relevance, None


def test_duplicates_group_near_identical_headlines_only():
    arts = [A("1", "Fake image of Pentagon explosion goes viral | CNN", "cnn.com", 1),
            A("2", "Fake Image of Pentagon Explosion Goes Viral!", "b.com", 2),
            A("3", "Fake image of a Pentagon explosion goes viral", "c.com", 3),
            A("4", "How a fake AI photo wiped billions off Wall Street", "d.com", 4),
            A("5", None, "e.com", 5), A("6", None, "f.com", 6)]
    g = cluster(arts)
    assert g["1"] == g["2"] == g["3"]
    assert len({g[k] for k in "1456"}) == 4  # missing headlines never match each other


def test_short_headlines_must_match_exactly():
    g = cluster([A("1", "Pentagon blast", "a.com", 1), A("2", "Pentagon blasts", "b.com", 2)])
    assert g["1"] != g["2"]


def test_publisher_group_merges_subdomains():
    assert publisher_group("news.bbc.co.uk") == publisher_group("bbc.co.uk") == "bbc.co.uk"
    assert publisher_group("tech.ifeng.com") == "ifeng.com"


def test_links_label_their_evidence():
    arts = [A("1", "x", "a.com", 1), A("2", "y", "b.com", 2), A("3", "x", "c.com", 3), A("4", "z", "a.com", 4)]
    groups = {"1": "1", "2": "2", "3": "1", "4": "4"}
    gkg = {"b.com/2": {"links": ["a.com/1"], "credits": []}, "c.com/3": {"links": [], "credits": ["Reuters"]},
           "a.com/4": {"links": ["a.com/1"], "credits": []}}
    out = {(e.source_article or e.source_name, e.target_article): (e.evidence, e.confidence)
           for e in build_links(arts, groups, gkg)}
    assert out == {("1", "2"): ("hyperlink", "confirmed"), ("Reuters", "3"): ("named-credit", "confirmed"),
                   ("1", "3"): ("near-identical-text", "possible")}  # own-site links are dropped


def test_agency_is_not_credited_on_its_own_site():
    out = build_links([A("1", "x", "reuters.com", 1)], {"1": "g"}, {"reuters.com/1": {"links": [], "credits": ["Reuters"]}})
    assert out == []


def test_truth_lag_keeps_day_precision_as_a_range():
    seen = datetime(2023, 5, 22, 14, 31, tzinfo=UTC)
    same_day = truth_lag(seen, date(2023, 5, 22))
    assert (same_day.min_hours, same_day.max_hours) == (0, 9.5)
    later = truth_lag(seen, date(2023, 5, 24))
    assert (later.min_hours, later.max_hours) == (33.5, 57.5)


def test_truth_lag_missing_or_earlier_fact_check():
    seen = datetime(2023, 5, 22, 14, 31, tzinfo=UTC)
    assert truth_lag(seen, None) is None
    assert truth_lag(seen, date(2023, 5, 20)) is None  # not a lag: our sources simply started later


def test_measures_ignore_unrelated_and_count_copies_once():
    arts = [A("0", "u", "z.com", 0, relevance="unrelated"), A("1", "x", "a.com", 1), A("2", "x", "b.com", 2, country="GB"),
            A("3", "y", "www2.a.com", 3), A("4", "w", "c.com", 4, country=None)]
    m = measure(arts, {"0": "g0", "1": "g1", "2": "g1", "3": "g3", "4": "g4"}, [], 2)
    assert m.first_seen.article_id == "1"
    assert m.relevant_articles == 4
    assert m.publishers == 3
    assert m.independent_publishers == 2  # b.com only ran a copy
    assert m.countries == 2
    assert m.peak_day.day == date(2023, 5, 22) and m.peak_day.articles == 4
    assert m.truth_lag is None


def test_story_rejects_unknown_or_missing_sources():
    from packages.analysis.schema import Sentence
    from packages.analysis.story import check

    good, bad = Sentence(text="a", source_ids=["1"]), Sentence(text="b", source_ids=["1", "404"])
    empty = Sentence.model_construct(text="c", source_ids=[])
    assert check([good, bad, empty], {"1"}) == [good]


def test_person_decision_wins_and_survives_rebuild(tmp_path):
    from packages.analysis.review import apply_review, read, write_queue

    a = A("1", "Explosion!", "a.com", 1)
    a.needs_review, a.decided_by, a.confidence, a.basis = True, "rule", 0.5, ""
    p = tmp_path / "review.csv"
    write_queue([a], p)
    text = p.read_text()
    p.write_text(text.replace("unclear,,,", "unclear,,repeats,EA"))
    apply_review([a], p)
    assert (a.stance, a.decided_by, a.needs_review) == ("repeats", "person", False)
    write_queue([a], p)
    assert read(p)["1"]["decision"] == "repeats"


def test_review_rejects_bad_values(tmp_path):
    from packages.analysis.review import apply_review, write_queue

    a = A("1", "Explosion!", "a.com", 1)
    a.needs_review = True
    p = tmp_path / "review.csv"
    write_queue([a], p)
    base = p.read_text()
    p.write_text(base.replace("unclear,,,", "unclear,,true,EA"))
    with pytest.raises(ValueError):
        apply_review([a], p)
    p.write_text(base.replace("unclear,,,", "unclear,,repeats,"))
    with pytest.raises(ValueError):
        apply_review([a], p)


def test_language_is_removed_before_grouping():
    import numpy as np

    from packages.analysis.variants import remove_language

    topic = np.array([[1.0, 0, 0], [0, 1.0, 0]] * 12)
    lang = np.repeat([[0, 0, 5.0], [0, 0, -5.0]], 12, axis=0)
    x = remove_language(topic + lang, ["en"] * 12 + ["es"] * 12)
    assert x[0] @ x[12] > 0.99  # same topic, different language
    assert x[0] @ x[1] < 0
