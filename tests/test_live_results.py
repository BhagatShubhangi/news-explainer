import time
from types import SimpleNamespace

from qdrant_client import QdrantClient

import config
import ingest
import shared
from tests.fake_models import FakeDense, FakeSparse

DAY = 86400


def build(monkeypatch, tmp_path):
    monkeypatch.setattr(ingest, "TextEmbedding", FakeDense)
    monkeypatch.setattr(ingest, "SparseTextEmbedding", FakeSparse)
    ingestor = ingest.NewsIngestor(client=QdrantClient(path=str(tmp_path)))
    now = time.time()
    for name, age_days, live in [
        ("feed-new", 1, False),
        ("feed-old", 60, False),
        ("live-new", 2, True),
        ("live-old", 30, True),
    ]:
        ingestor._upsert_article(
            url=f"http://x/{name}", title=name, source="Test", category="x",
            iso_date="", timestamp=now - age_days * DAY,
            content="Some article text about the economy. " * 10, is_live=live,
        )
    return ingestor


def stored_titles(client):
    points, _ = client.scroll(config.COLLECTION_NAME, limit=50, with_payload=["title"])
    return sorted(p.payload["title"] for p in points)


def test_purge_removes_only_old_live_articles(monkeypatch, tmp_path):
    ingestor = build(monkeypatch, tmp_path)
    ingestor.purge_old_live(days=7)
    assert stored_titles(ingestor.client) == ["feed-new", "feed-old", "live-new"]


def test_front_page_list_excludes_live_articles(monkeypatch, tmp_path):
    ingestor = build(monkeypatch, tmp_path)
    monkeypatch.setattr(shared, "get_rag_engine", lambda: SimpleNamespace(client=ingestor.client))
    getattr(shared.get_all_articles, "clear", lambda: None)()
    titles = sorted(a["title"] for a in shared.get_all_articles())
    assert titles == ["feed-new", "feed-old"]
