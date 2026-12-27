"""
Shared utilities, cached Qdrant/RAG access, clustering, and overlap detection.
"""

import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

import streamlit as st
from qdrant_client import models

import config
from rag import NewsRAGEngine


@st.cache_resource(show_spinner="Loading search models... the first run downloads about 100 MB.")
def get_rag_engine() -> NewsRAGEngine:
    """Singleton RAG engine shared across all views in the Streamlit process."""
    engine = NewsRAGEngine()
    engine.ingestor  # creates the collection on first run, so searches work on an empty archive
    return engine


def get_stats() -> int:
    """Returns total indexed chunk count."""
    rag = get_rag_engine()
    try:
        collections = [c.name for c in rag.client.get_collections().collections]
        if config.COLLECTION_NAME in collections:
            return rag.client.count(config.COLLECTION_NAME).count
    except Exception:
        pass
    return 0


@st.cache_data(ttl=120)
def get_all_articles() -> List[Dict]:
    """Retrieves all unique articles (chunk_index=0) sorted newest first."""
    rag = get_rag_engine()
    try:
        all_points = []
        offset = None
        while True:
            points, next_offset = rag.client.scroll(
                collection_name=config.COLLECTION_NAME,
                scroll_filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="chunk_index",
                            match=models.MatchValue(value=0),
                        )
                    ],
                    # live-search results stay searchable but do not reshape the front page
                    must_not=[
                        models.FieldCondition(
                            key="is_live",
                            match=models.MatchValue(value=True),
                        )
                    ],
                ),
                limit=250,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            all_points.extend(points)
            if next_offset is None:
                break
            offset = next_offset

        articles = []
        seen_urls = set()
        for p in all_points:
            payload = p.payload or {}
            url = payload.get("url", "")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            articles.append(payload)

        articles.sort(key=lambda a: float(a.get("published_timestamp", 0) or 0), reverse=True)
        return articles
    except Exception:
        return []


def clear_article_cache():
    get_all_articles.clear()


def relative_time(pub_ts: Optional[float], pub_iso: str = "") -> str:
    """Formats a Unix timestamp into a crisp newsroom relative timestamp."""
    if not pub_ts:
        return pub_iso[:10] if pub_iso else "—"
    now_ts = datetime.now(timezone.utc).timestamp()
    diff = max(0, now_ts - float(pub_ts))
    if diff < 3600:
        mins = max(1, int(diff / 60))
        return f"{mins}m ago"
    if diff < 86400:
        return f"{int(diff / 3600)}h ago"
    days = int(diff / 86400)
    if days <= 7:
        return f"{days}d ago"
    try:
        return datetime.fromtimestamp(float(pub_ts), tz=timezone.utc).strftime("%b %d")
    except Exception:
        return pub_iso[:10]


_STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "it", "its", "he", "she", "they",
    "we", "you", "his", "her", "their", "our", "this", "that", "these", "those",
    "what", "which", "who", "whom", "how", "where", "when", "why", "not", "no",
    "as", "if", "then", "than", "too", "very", "just", "about", "up", "out",
    "so", "after", "before", "between", "under", "over", "again", "more", "most",
    "some", "any", "each", "all", "both", "few", "other", "into", "through",
    "during", "while", "says", "said", "new", "also", "news", "amid", "set",
    "make", "makes", "get", "gets", "got", "take", "takes", "took", "many",
    "much", "one", "two", "three", "four", "five", "first", "last", "here",
    "there", "now", "still", "even", "well", "back", "like", "live", "watch",
    "video", "year", "years", "day", "days", "week", "ahead", "says", "report",
    "reports", "world", "people", "man", "woman", "time", "could", "against",
    "calls", "plans", "plan", "eyes", "next", "found", "leaves", "leave",
    "near", "says", "why", "inside", "look", "looks",
}


def _extract_topic_words(title: str) -> List[str]:
    cleaned = re.sub(r"[^a-zA-Z\s-]", " ", (title or "").lower())
    return [w for w in cleaned.split() if w not in _STOP_WORDS and len(w) > 3]


def cluster_articles(articles: List[Dict], max_clusters: int = 6) -> List[Dict]:
    """
    Groups articles into active storyline clusters using shared headline keywords.
    Prioritizes multi-source clusters (stories covered by 2+ independent outlets).
    """
    if not articles:
        return []

    article_kw_sets = [set(_extract_topic_words(a.get("title", ""))) for a in articles]

    global_freq = Counter()
    for kw_set in article_kw_sets:
        for w in kw_set:
            global_freq[w] += 1

    # Anchor keywords must appear in 2-12 articles (not overly generic)
    sig_keywords = [
        w for w, c in global_freq.most_common()
        if 2 <= c <= max(12, len(articles) // 3)
    ]

    clusters: List[Dict] = []
    assigned = set()

    for anchor_kw in sig_keywords:
        if len(clusters) >= max_clusters:
            break

        idxs = [
            i for i, kw_set in enumerate(article_kw_sets)
            if i not in assigned and anchor_kw in kw_set
        ]
        if len(idxs) < 2:
            continue

        # Score cluster: prefer multi-source coverage + recency
        cluster_arts = [articles[i] for i in idxs]
        sources = sorted({a.get("source", "") for a in cluster_arts if a.get("source")})
        if len(sources) < 2 and len(clusters) < max_clusters // 2:
            # Skip single-source-only early if we can find cross-outlet stories first
            pass

        # Pick top shared/frequent keywords inside cluster for a clean label
        local_freq = Counter()
        for i in idxs:
            for w in article_kw_sets[i]:
                if global_freq[w] >= 2:
                    local_freq[w] += 1

        label_words = [w for w, _ in local_freq.most_common(3)]
        if anchor_kw not in label_words:
            label_words = [anchor_kw] + label_words[:2]
        topic_label = " · ".join(w.title() for w in label_words[:2])
        query_hint = " ".join(label_words[:3])

        clusters.append({
            "topic": topic_label,
            "query": query_hint,
            "articles": sorted(cluster_arts, key=lambda a: float(a.get("published_timestamp", 0) or 0), reverse=True),
            "keywords": label_words[:4],
            "sources": sources,
            "count": len(cluster_arts),
            "multi_source": len(sources) >= 2,
            "latest_ts": max(float(a.get("published_timestamp", 0) or 0) for a in cluster_arts),
        })
        for i in idxs:
            assigned.add(i)

    # Sort multi-source recent clusters first
    clusters.sort(key=lambda c: (c["multi_source"], c["latest_ts"], c["count"]), reverse=True)
    return clusters[:max_clusters]


def get_overlapping_topics(articles: List[Dict], max_topics: int = 6) -> List[Dict]:
    """Returns stories explicitly covered by at least 2 DIFFERENT news outlets."""
    clusters = cluster_articles(articles, max_clusters=14)
    overlaps = [c for c in clusters if len(c["sources"]) >= 2]
    return overlaps[:max_topics]


def get_source_counts(articles: List[Dict]) -> Dict[str, int]:
    """Returns article count per source outlet sorted descending."""
    counts = Counter()
    for a in articles:
        counts[a.get("source", "Unknown")] += 1
    return dict(counts.most_common())
