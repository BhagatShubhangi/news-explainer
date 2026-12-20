"""
One-time migration: rewrites the stored 'source' of every article from the feed name
(e.g. 'BBC World') to the publisher name (e.g. 'BBC'), and keeps the old name in 'feed'.
Safe to run more than once.

Close the Streamlit app first (the local database allows one process at a time).

Usage:  python migrate_publishers.py
"""

import json

from qdrant_client import QdrantClient, models

import config
from publishers import canonical_publisher

if hasattr(config, "get_qdrant_client"):
    client = config.get_qdrant_client()
else:
    client = QdrantClient(path=config.QDRANT_STORAGE_PATH)

with open("feeds.json", encoding="utf-8") as fh:
    feeds = json.load(fh)
feed_to_publisher = {f["name"]: canonical_publisher(f.get("publisher") or f["name"]) for f in feeds}

# Every distinct 'source' value currently stored
seen, offset = set(), None
while True:
    points, offset = client.scroll(
        config.COLLECTION_NAME, limit=500, offset=offset, with_payload=["source"], with_vectors=False
    )
    seen.update((p.payload or {}).get("source", "") for p in points)
    if offset is None:
        break

changed = 0
for old in sorted(s for s in seen if s):
    new = feed_to_publisher.get(old) or canonical_publisher(old)
    payload = {"source": new}
    if old in feed_to_publisher:
        payload["feed"] = old
    selector = models.Filter(
        must=[models.FieldCondition(key="source", match=models.MatchValue(value=old))]
    )
    client.set_payload(config.COLLECTION_NAME, payload=payload, points=selector)
    if new != old:
        changed += 1
        print(f"{old!r} -> {new!r}")

print(f"\nDone. {changed} source name(s) updated. Restart the app to see the change.")
