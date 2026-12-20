import time

import feedparser

from ingest import NewsIngestor

parse = NewsIngestor.parse_published_date  # does not use self


def entry(inner_xml):
    xml = (
        '<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>'
        f"<item><title>x</title>{inner_xml}</item></channel></rss>"
    )
    return feedparser.parse(xml).entries[0]


def test_offset_is_converted_to_utc():
    iso, ts = parse(None, entry("<pubDate>Sun, 20 Dec 2026 10:30:00 +0530</pubDate>"))
    assert iso.startswith("2026-12-20T05:00:00")
    assert ts == 1797742800


def test_missing_date_is_unknown_not_now():
    assert parse(None, entry("")) == ("", 0.0)


def test_garbage_date_is_unknown():
    assert parse(None, entry("<pubDate>not a date</pubDate>")) == ("", 0.0)


def test_future_date_is_clamped_to_now():
    _, ts = parse(None, entry("<pubDate>Mon, 01 Jan 2035 00:00:00 GMT</pubDate>"))
    assert ts <= time.time() + 1
