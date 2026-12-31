from datetime import date

from packages.analysis.normalise import HOAXES, canonical_url, clean, matches, title_key, url_date


def test_url_date_reads_common_layouts():
    assert url_date("https://x.com/2020/04/05/story") == date(2020, 4, 5)
    assert url_date("https://x.com/news/2020-04-05-story") == date(2020, 4, 5)
    assert url_date("https://x.com/a/20200405/story") == date(2020, 4, 5)


def test_url_date_rejects_impossible_or_absent_dates():
    assert url_date("https://x.com/2020/13/45/story") is None
    assert url_date("https://x.com/article-52164358") is None
    assert url_date("https://x.com/2020/04/story") is None  # month only: not a day


def test_canonical_url_merges_tracking_scheme_www_and_amp():
    a = canonical_url("http://www.x.com/story/?utm_source=a&id=3#top")
    assert a == canonical_url("https://x.com/story?id=3")
    assert canonical_url("https://x.com/story/amp/") == canonical_url("https://x.com/story")
    assert canonical_url("https://x.com/a?id=1") != canonical_url("https://x.com/a?id=2")


def test_clean_decodes_entities_and_whitespace():
    assert clean("Plze&#x148;  a\n b") == "Plzeň a b"


def test_title_key_ignores_publisher_suffix_case_and_punctuation():
    assert title_key("5G masts torched! | BBC News") == title_key("5g Masts Torched")


def test_matching_5g():
    h = HOAXES["5g"]
    assert matches(h, "UK debunks 5G-coronavirus link", "")
    assert matches(h, "", "https://x.com/5g-covid-19-conspiracy")
    assert matches(h, "Вышки 5G и коронавирус", "")
    assert not matches(h, "Samsung launches 5G phone", "")
    assert not matches(h, "15g of coronavirus", "")


def test_matching_pentagon():
    h = HOAXES["pentagon"]
    assert matches(h, "Fake image of Pentagon explosion shared", "")
    assert not matches(h, "Pentagon budget vote", "")


def test_matching_note():
    h = HOAXES["note2000"]
    assert matches(h, "", "http://x.in/new-rs-2000-notes-gps-nano-chip-rumour")
    assert not matches(h, "", "http://x.in/new-rs-2000-notes-atm-queue")
    assert not matches(h, "", "http://x.com/2016/11/09/blue-chip-stocks-2000-points")


def test_gal_row_uses_file_time_as_seen_and_keeps_publisher_date():
    from packages.sources.gdelt import gal_row

    a = {"url": "https://x.lu/a", "title": "T", "domain": "x.lu", "lang": "fr", "date": "2023-01-30T06:06:52.000Z"}
    r = gal_row(a, "T", "202305221601")
    assert r["seen"] == "2023-05-22T16:01:00Z"
    assert r["publisher_date"] == "2023-01-30T06:06:52.000Z"
