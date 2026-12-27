import calendar
import gzip
import html
import json
import logging
import os
import re
import time
import urllib.parse
import urllib.request
import uuid
import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional, Tuple

import dateparser
import feedparser
import trafilatura
from trafilatura.settings import use_config
from fastembed import SparseTextEmbedding, TextEmbedding
from qdrant_client import QdrantClient, models

import config
import scraping
from publishers import canonical_publisher
from scraping import USER_AGENT

# Local Qdrant ignores payload indexes and warns about it; the indexes only matter on a Qdrant server
warnings.filterwarnings("ignore", message="Payload indexes have no effect")

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
# Silence noisy trafilatura parser errors when sites block scraping (we fall back cleanly to RSS summary)
logging.getLogger("trafilatura").setLevel(logging.CRITICAL)
logging.getLogger("trafilatura.core").setLevel(logging.CRITICAL)
logging.getLogger("trafilatura.downloads").setLevel(logging.CRITICAL)
logging.getLogger("courlan").setLevel(logging.CRITICAL)
# Parallel page downloads to one site make urllib3 log harmless "Connection pool is full" warnings
logging.getLogger("urllib3.connectionpool").setLevel(logging.ERROR)
logging.getLogger("htmldate").setLevel(logging.CRITICAL)



def clean_html_text(raw: str) -> str:
    """Strips HTML tags, unescapes entities, and normalizes whitespace."""
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


_TRAFILATURA_CONFIG = use_config()
_TRAFILATURA_CONFIG.set("DEFAULT", "DOWNLOAD_TIMEOUT", str(config.SCRAPE_TIMEOUT_S))
_TRAFILATURA_CONFIG.set("DEFAULT", "USER_AGENTS", USER_AGENT)  # identify as our bot, not as trafilatura


def fetch_feed(url: str):
    """Downloads a feed with a hard timeout, then parses it (feedparser itself has no timeout)."""
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
            "Accept-Encoding": "gzip",
        },
    )
    with urllib.request.urlopen(request, timeout=config.FEED_TIMEOUT_S) as response:
        data = response.read()
        if response.headers.get("Content-Encoding", "").lower() == "gzip":
            data = gzip.decompress(data)
    return feedparser.parse(data)


class NewsIngestor:
    def __init__(
        self,
        client: Optional[QdrantClient] = None,
        dense_model: Optional[TextEmbedding] = None,
        sparse_model: Optional[SparseTextEmbedding] = None,
    ):
        logging.info("Initializing vector embeddings and Qdrant storage...")
        self.dense_model = dense_model or TextEmbedding(model_name=config.DENSE_MODEL_NAME)
        self.sparse_model = sparse_model or SparseTextEmbedding(model_name=config.SPARSE_MODEL_NAME)
        self.client = client or QdrantClient(path=config.QDRANT_STORAGE_PATH)
        self._ensure_collection()

    def _ensure_collection(self):
        """Ensures the Qdrant hybrid collection exists."""
        collections = [c.name for c in self.client.get_collections().collections]
        if config.COLLECTION_NAME not in collections:
            logging.info(f"Creating collection '{config.COLLECTION_NAME}'...")
            self.client.create_collection(
                collection_name=config.COLLECTION_NAME,
                vectors_config={
                    "dense": models.VectorParams(
                        size=384,
                        distance=models.Distance.COSINE,
                    )
                },
                sparse_vectors_config={
                    "sparse": models.SparseVectorParams(
                        index=models.SparseIndexParams(on_disk=False)
                    )
                },
            )
            self.client.create_payload_index(
                collection_name=config.COLLECTION_NAME,
                field_name="published_timestamp",
                field_schema=models.PayloadSchemaType.FLOAT,
            )
            logging.info("Collection initialized successfully.")

    def load_feeds(self) -> List[Dict]:
        """Loads configured RSS feeds from json."""
        if not os.path.exists(config.FEEDS_FILE):
            logging.warning("Feeds file not found.")
            return []
        with open(config.FEEDS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    def parse_published_date(self, entry) -> Tuple[str, float]:
        """Returns (ISO date, unix timestamp) in UTC, or ("", 0.0) when the feed has no usable date."""
        ts = None
        parsed = entry.get("published_parsed") or entry.get("updated_parsed")
        if parsed:
            try:
                ts = float(calendar.timegm(parsed))
            except Exception:
                ts = None

        if ts is None:
            for key in ["published", "updated", "pubDate", "created"]:
                raw_date = entry.get(key)
                if not raw_date:
                    continue
                try:
                    dt = dateparser.parse(raw_date)
                except Exception:
                    dt = None
                if dt:
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    ts = dt.timestamp()
                    break

        if ts is None:
            return "", 0.0  # unknown date: ranks last and is excluded from date filters

        ts = min(ts, datetime.now(timezone.utc).timestamp())  # a future date is a feed error
        return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(), ts

    def extract_article_content(self, url: str, fallback_summary: str, allow_scrape: bool = True) -> str:
        """Fetches full article text using trafilatura, falling back to cleaned RSS summary."""
        if allow_scrape and "news.google.com" not in url and scraping.ready_to_fetch(url):
            try:
                downloaded = trafilatura.fetch_url(url, config=_TRAFILATURA_CONFIG)
                if downloaded:
                    extracted = trafilatura.extract(
                        downloaded,
                        include_comments=False,
                        include_tables=False,
                        no_fallback=False,
                    )
                    if extracted and len(extracted.strip()) > 150:
                        return extracted.strip()
            except Exception as e:
                logging.debug(f"Failed to scrape full text from {url}: {e}")

        return clean_html_text(fallback_summary)

    def chunk_text(self, text: str, max_words: int = 200, overlap_words: int = 30) -> List[str]:
        """Splits article text into overlapping paragraph-friendly chunks."""
        paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
        chunks = []
        current_chunk = []
        current_word_count = 0

        for p in paragraphs:
            words = p.split()
            if current_word_count + len(words) <= max_words:
                current_chunk.extend(words)
                current_word_count += len(words)
            else:
                if current_chunk:
                    chunks.append(" ".join(current_chunk))
                    current_chunk = (
                        current_chunk[-overlap_words:]
                        if len(current_chunk) > overlap_words
                        else []
                    )
                    current_word_count = len(current_chunk)
                current_chunk.extend(words)
                current_word_count += len(words)

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks if chunks else [text]

    def is_already_ingested(self, article_url: str) -> bool:
        """Checks if URL already exists in Qdrant."""
        filter_url = models.Filter(
            must=[
                models.FieldCondition(
                    key="url",
                    match=models.MatchValue(value=article_url),
                )
            ]
        )
        points, _ = self.client.scroll(
            collection_name=config.COLLECTION_NAME,
            scroll_filter=filter_url,
            limit=1,
            with_payload=False,
        )
        return len(points) > 0

    def _upsert_article(
        self,
        url: str,
        title: str,
        source: str,
        category: str,
        iso_date: str,
        timestamp: float,
        content: str,
        is_live: bool = False,
        feed: str = "",
    ) -> List[Dict]:
        """Chunks, embeds, and upserts a single article into Qdrant; returns payload dicts."""
        chunks = self.chunk_text(content)
        # Prepend title to first chunk for stronger BM25/dense recall on headline terms
        embed_inputs = [f"{title}. {c}" if idx == 0 else c for idx, c in enumerate(chunks)]

        dense_vecs = list(self.dense_model.embed(embed_inputs))
        sparse_vecs = list(self.sparse_model.embed(embed_inputs))

        points = []
        payloads = []
        for idx, (chunk_text, d_vec, s_vec) in enumerate(zip(chunks, dense_vecs, sparse_vecs)):
            point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{url}_{idx}"))
            payload = {
                "url": url,
                "title": title,
                "source": source,
                "feed": feed or source,
                "category": category,
                "published_date": iso_date,
                "published_timestamp": timestamp,
                "chunk_index": idx,
                "total_chunks": len(chunks),
                "text": chunk_text,
                "is_live": is_live,
            }
            payloads.append(payload)
            points.append(
                models.PointStruct(
                    id=point_id,
                    vector={
                        "dense": d_vec.tolist(),
                        "sparse": models.SparseVector(
                            indices=s_vec.indices.tolist(),
                            values=s_vec.values.tolist(),
                        ),
                    },
                    payload=payload,
                )
            )

        if points:
            self.client.upsert(collection_name=config.COLLECTION_NAME, points=points)
        return payloads

    def ingest_feed(self, feed_meta: Dict) -> int:
        """Parses a single feed and indexes new articles."""
        feed_name = feed_meta["name"]
        feed_url = feed_meta["url"]
        category = feed_meta.get("category", "General")
        publisher = canonical_publisher(feed_meta.get("publisher") or feed_name)
        logging.info(f"Fetching feed: {feed_name} ({feed_url})")

        try:
            parsed = fetch_feed(feed_url)
        except Exception as e:
            logging.warning(f"Skipping feed {feed_name}: {e}")
            return 0
        entries = parsed.entries[: config.MAX_ARTICLES_PER_FEED]
        ingested_count = 0

        pending = []
        for entry in entries:
            url = getattr(entry, "link", None)
            title = clean_html_text(getattr(entry, "title", ""))
            summary = getattr(entry, "summary", "")

            if not url or not title:
                continue

            if self.is_already_ingested(url):
                continue

            pending.append((entry, url, title, summary))

        # Download article pages in parallel (network bound); embedding and saving stay sequential
        with ThreadPoolExecutor(max_workers=config.SCRAPE_WORKERS) as pool:
            contents = list(pool.map(lambda p: self.extract_article_content(p[1], p[3], allow_scrape=True), pending))

        for (entry, url, title, _), content in zip(pending, contents):
            iso_date, timestamp = self.parse_published_date(entry)

            if len(content) < 40:
                continue

            logging.info(f"Ingesting: '{title[:55]}' from {feed_name}")
            self._upsert_article(
                url=url,
                title=title,
                source=publisher,
                feed=feed_name,
                category=category,
                iso_date=iso_date,
                timestamp=timestamp,
                content=content,
                is_live=False,
            )
            ingested_count += 1

        return ingested_count

    def fetch_live_topic(
        self,
        query: str,
        max_results: int = config.LIVE_SEARCH_MAX_RESULTS,
        source_hint: Optional[str] = None,
    ) -> Tuple[int, List[Dict]]:
        """
        Fetches live news coverage for ANY user query via Google News RSS (free, no API key),
        indexes new articles into Qdrant so future searches improve, and returns article payloads.
        """
        search_q = f"{query} {source_hint}".strip() if source_hint else query.strip()
        encoded_q = urllib.parse.quote_plus(search_q)
        rss_url = f"https://news.google.com/rss/search?q={encoded_q}&hl=en-US&gl=US&ceid=US:en"

        try:
            parsed = fetch_feed(rss_url)
        except Exception as e:
            logging.error(f"Live Google News RSS error for '{query}': {e}")
            return 0, []

        entries = (parsed.entries or [])[:max_results]
        new_count = 0
        collected: List[Dict] = []

        for entry in entries:
            url = getattr(entry, "link", None)
            raw_title = clean_html_text(getattr(entry, "title", ""))
            summary = getattr(entry, "summary", "")

            if not url or not raw_title:
                continue

            # Extract outlet name cleanly from Google News <source> tag or trailing " - Outlet"
            source_name = ""
            if hasattr(entry, "source") and isinstance(entry.source, dict):
                source_name = clean_html_text(entry.source.get("title", ""))
            if " - " in raw_title:
                parts = raw_title.rsplit(" - ", 1)
                if not source_name and len(parts[1]) < 45:
                    source_name = parts[1].strip()
                title = parts[0].strip()
            else:
                title = raw_title
            if not source_name:
                source_name = "Google News"
            source_name = canonical_publisher(source_name)

            iso_date, timestamp = self.parse_published_date(entry)
            cleaned_summary = clean_html_text(summary)

            # Avoid useless duplicate "Title - Source" as the only body
            if cleaned_summary.lower().startswith(title.lower()[:30]):
                content = cleaned_summary
            elif len(cleaned_summary) > 30:
                content = f"{title}. {cleaned_summary}"
            else:
                content = f"{title} (reported by {source_name})."

            if not self.is_already_ingested(url):
                payloads = self._upsert_article(
                    url=url,
                    title=title,
                    source=source_name,
                    feed="Google News",
                    category="Live Search",
                    iso_date=iso_date,
                    timestamp=timestamp,
                    content=content,
                    is_live=True,
                )
                new_count += 1
                if payloads:
                    collected.append(payloads[0])
            else:
                collected.append({
                    "url": url,
                    "title": title,
                    "source": source_name,
                    "category": "Live Search",
                    "published_date": iso_date,
                    "published_timestamp": timestamp,
                    "text": content,
                    "is_live": True,
                })

        return new_count, collected

    def purge_old_live(self, days: Optional[int] = None) -> None:
        """Removes live-search articles older than the retention window so the archive cannot grow without limit."""
        days = config.LIVE_RETENTION_DAYS if days is None else days
        cutoff = time.time() - days * 86400
        self.client.delete(
            collection_name=config.COLLECTION_NAME,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(key="is_live", match=models.MatchValue(value=True)),
                        models.FieldCondition(key="published_timestamp", range=models.Range(lt=cutoff)),
                    ]
                )
            ),
        )

    def run_all(self, progress_callback: Optional[Callable[[int, int, str], None]] = None) -> int:
        """Runs ingestion across all configured feeds."""
        feeds = self.load_feeds()
        total_feeds = len(feeds)
        total_new = 0
        start_t = time.time()
        scraping.reset_stats()
        logging.info(f"Starting ingestion across {total_feeds} feeds...")

        for idx, feed in enumerate(feeds, 1):
            if progress_callback:
                progress_callback(idx, total_feeds, feed["name"])
            try:
                count = self.ingest_feed(feed)
                total_new += count
            except Exception as e:
                logging.error(f"Error reading feed {feed['name']}: {e}")

        try:
            self.purge_old_live()
        except Exception as e:
            logging.warning(f"Could not purge old live-search articles: {e}")

        duration = time.time() - start_t
        logging.info(f"Ingestion complete: {total_new} new articles indexed in {duration:.1f}s.")
        logging.info(
            f"Scraping: {scraping.stats['fetched']} pages downloaded, "
            f"{scraping.stats['blocked_by_robots']} skipped because robots.txt disallows them (RSS summary used)."
        )
        return total_new


if __name__ == "__main__":
    ingestor = NewsIngestor()
    ingestor.run_all()
