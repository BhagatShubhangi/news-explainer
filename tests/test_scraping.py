import time

import pytest
from trafilatura import downloads

import ingest
import scraping
from scraping import DomainThrottle, RobotsCache

ROBOTS_TXT = """User-agent: *
Disallow: /private/
Crawl-delay: 2

User-agent: NewsExplainerBot
Disallow: /blocked/
Crawl-delay: 3
"""


def cache(status, text="", calls=None):
    def fake_fetch(url):
        if calls is not None:
            calls.append(url)
        return status, text

    return RobotsCache("Mozilla/5.0 (compatible; NewsExplainerBot/1.0)", fetch=fake_fetch)


def test_disallowed_paths_are_blocked_and_others_allowed():
    robots = cache(200, ROBOTS_TXT)
    assert robots.allowed("https://news.example/story/1")
    assert not robots.allowed("https://news.example/blocked/page")


def test_crawl_delay_is_read_and_capped():
    assert cache(200, ROBOTS_TXT).crawl_delay("https://news.example/a") == 3.0
    assert cache(200, "User-agent: *\nCrawl-delay: 999").crawl_delay("https://x.example/a") == scraping.MAX_CRAWL_DELAY_S


@pytest.mark.parametrize("status", [404, 410])
def test_missing_robots_txt_allows_everything(status):
    assert cache(status).allowed("https://news.example/anything")


@pytest.mark.parametrize("status", [401, 403, 429, 500, 503, 0])
def test_unreadable_robots_txt_is_treated_as_disallow(status):
    assert not cache(status).allowed("https://news.example/story")


def test_robots_txt_is_downloaded_once_per_site():
    calls = []
    robots = cache(200, ROBOTS_TXT, calls)
    for path in ("a", "b", "c"):
        robots.allowed(f"https://news.example/{path}")
    robots.allowed("https://other.example/a")
    assert calls == ["https://news.example/robots.txt", "https://other.example/robots.txt"]


def test_a_slow_robots_txt_does_not_block_other_sites():
    import threading

    calls = []

    def slow_fetch(url):
        calls.append(url)
        time.sleep(0.3)
        return 200, ROBOTS_TXT

    robots = RobotsCache("Mozilla/5.0 (compatible; NewsExplainerBot/1.0)", fetch=slow_fetch)
    urls = ["https://a.example/x", "https://b.example/x", "https://a.example/y", "https://b.example/y"]
    threads = [threading.Thread(target=robots.allowed, args=(u,)) for u in urls]
    start = time.monotonic()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    elapsed = time.monotonic() - start
    assert elapsed < 0.55, "the two sites were fetched one after the other"
    assert sorted(calls) == ["https://a.example/robots.txt", "https://b.example/robots.txt"]


def test_throttle_spaces_requests_to_the_same_host_only():
    throttle = DomainThrottle(0.15)
    start = time.monotonic()
    for _ in range(3):
        throttle.wait("a.example")
    assert time.monotonic() - start >= 0.28
    start = time.monotonic()
    throttle.wait("b.example")
    assert time.monotonic() - start < 0.1


def test_ready_to_fetch_counts_blocked_pages(monkeypatch):
    monkeypatch.setattr(scraping, "ROBOTS", cache(200, ROBOTS_TXT))
    monkeypatch.setattr(scraping, "THROTTLE", DomainThrottle(0.0))
    monkeypatch.setattr(scraping.config, "RESPECT_ROBOTS", True)
    scraping.reset_stats()
    assert scraping.ready_to_fetch("https://news.example/blocked/x") is False
    assert scraping.stats["blocked_by_robots"] == 1


def test_blocked_page_falls_back_to_the_rss_summary(monkeypatch):
    monkeypatch.setattr(scraping, "ready_to_fetch", lambda url: False)

    def must_not_be_called(*args, **kwargs):
        raise AssertionError("page was downloaded despite robots.txt")

    monkeypatch.setattr(ingest.trafilatura, "fetch_url", must_not_be_called)
    text = ingest.NewsIngestor.extract_article_content(None, "https://news.example/blocked/x", "<p>RSS summary text</p>")
    assert "RSS summary text" in text


def test_page_requests_identify_as_our_bot():
    headers = downloads._determine_headers(ingest._TRAFILATURA_CONFIG)
    assert headers["User-Agent"] == scraping.USER_AGENT
    assert "NewsExplainerBot" in headers["User-Agent"]
