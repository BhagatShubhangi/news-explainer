"""
Polite scraping: an identifying user agent, robots.txt, and a delay between requests to the same site.

If a site's robots.txt disallows a page (or cannot be read), the page is not downloaded and
ingestion falls back to the short RSS summary instead.
"""

import collections
import logging
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Optional, Tuple
from urllib.robotparser import RobotFileParser

import config

BOT_NAME = "NewsExplainerBot"  # robots.txt rules are matched on this token, not on the full string
USER_AGENT = f"Mozilla/5.0 (compatible; {BOT_NAME}/1.0)"
MAX_CRAWL_DELAY_S = 10.0

stats = collections.Counter()  # "fetched" / "blocked_by_robots"; reset at the start of each ingestion run


def reset_stats() -> None:
    stats.clear()


class RobotsCache:
    """Downloads and caches robots.txt once per site."""

    def __init__(self, user_agent: str, fetch: Optional[Callable[[str], Tuple[int, str]]] = None, bot_name: str = BOT_NAME):
        self.user_agent = user_agent
        self.bot_name = bot_name
        self._fetch = fetch or self._download
        self._rules = {}  # "https://host" -> RobotFileParser, None (allow all) or False (allow none)
        self._lock = threading.Lock()  # guards _origin_locks only
        self._origin_locks = {}  # one lock per site, so a slow robots.txt never blocks other sites

    def _download(self, robots_url: str) -> Tuple[int, str]:
        request = urllib.request.Request(robots_url, headers={"User-Agent": self.user_agent})
        try:
            with urllib.request.urlopen(request, timeout=config.SCRAPE_TIMEOUT_S) as response:
                return response.status, response.read(500_000).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, ""
        except Exception:
            return 0, ""  # network failure

    def _load(self, origin: str):
        status, text = self._fetch(f"{origin}/robots.txt")
        if 200 <= status < 300:
            parser = RobotFileParser()
            parser.parse(text.splitlines())
            return parser
        if status in (401, 403, 429):
            return False  # the site is blocking or rate-limiting us: be cautious and do not scrape
        if 400 <= status < 500:
            return None  # 404/410 and similar: no robots.txt, everything is allowed
        return False  # unreachable or server error: be cautious and do not scrape

    def _get(self, url: str):
        parts = urllib.parse.urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        with self._lock:
            origin_lock = self._origin_locks.setdefault(origin, threading.Lock())
        with origin_lock:
            if origin not in self._rules:
                self._rules[origin] = self._load(origin)
            return self._rules[origin]

    def allowed(self, url: str) -> bool:
        rules = self._get(url)
        if rules is None:
            return True
        if rules is False:
            return False
        return rules.can_fetch(self.bot_name, url)

    def crawl_delay(self, url: str) -> float:
        rules = self._get(url)
        if not rules:
            return 0.0
        delay = rules.crawl_delay(self.bot_name) or 0
        return min(float(delay), MAX_CRAWL_DELAY_S)


class DomainThrottle:
    """Spaces requests to the same host at least `min_interval` seconds apart, even across threads."""

    def __init__(self, min_interval: float):
        self.min_interval = min_interval
        self._next_slot = {}
        self._lock = threading.Lock()

    def wait(self, host: str, interval: float = 0.0) -> None:
        interval = max(self.min_interval, interval)
        with self._lock:
            now = time.monotonic()
            slot = max(now, self._next_slot.get(host, 0.0))
            self._next_slot[host] = slot + interval
        if slot > now:
            time.sleep(slot - now)


ROBOTS = RobotsCache(USER_AGENT)
THROTTLE = DomainThrottle(config.SCRAPE_DOMAIN_DELAY_S)


def ready_to_fetch(url: str) -> bool:
    """True when the page may be downloaded now (after honouring robots.txt and the per-site delay)."""
    host = urllib.parse.urlsplit(url).netloc
    if config.RESPECT_ROBOTS:
        if not ROBOTS.allowed(url):
            stats["blocked_by_robots"] += 1
            logging.debug(f"robots.txt does not allow scraping {url}; using the RSS summary")
            return False
        THROTTLE.wait(host, ROBOTS.crawl_delay(url))
    else:
        THROTTLE.wait(host)
    stats["fetched"] += 1
    return True
