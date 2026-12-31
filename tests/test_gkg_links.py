from packages.sources.gkg_links import agencies_in, parse_row

OURS = {"x.com/a": "x.com/a", "y.com/b": "y.com/b"}


def line(url, extras):
    return "\t".join(["id", "20230522", "1", "x.com", url, *[""] * 21, extras]).encode()


def test_keeps_only_links_to_our_articles_and_never_self_links():
    r = parse_row(line("https://www.x.com/a?utm_source=q", "<PAGE_LINKS>https://y.com/b/;https://z.com/c;http://x.com/a</PAGE_LINKS>"), OURS)
    assert r["article"] == "x.com/a"
    assert r["links"] == ["y.com/b"]


def test_ignores_other_articles_and_broken_rows():
    assert parse_row(line("https://z.com/c", ""), OURS) is None
    assert parse_row(b"", OURS) is None


def test_personal_author_names_are_never_kept():
    r = parse_row(line("https://x.com/a", "<PAGE_AUTHORS>Jane Doe, The Associated Press</PAGE_AUTHORS>"), OURS)
    assert r["credits"] == ["Associated Press"]
    assert "Jane" not in str(r)


def test_agency_names_need_word_boundaries():
    assert agencies_in("Capital staff") == []
    assert agencies_in("Reuters") == ["Reuters"]
