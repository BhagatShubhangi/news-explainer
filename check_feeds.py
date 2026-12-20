"""
Checks every feed in feeds.json and reports which ones work.

Usage:  python check_feeds.py            (checks feeds.json)
        python check_feeds.py other.json

Delete the entries that print FAIL, then run ingestion.
"""

import json
import sys

from ingest import fetch_feed  # the same download path the real ingestion uses

path = sys.argv[1] if len(sys.argv) > 1 else "feeds.json"
with open(path, encoding="utf-8") as fh:
    feeds = json.load(fh)

failed = []
for feed in feeds:
    try:
        count = len(fetch_feed(feed["url"]).entries)
        error = "no items"
    except Exception as exc:
        count, error = 0, str(exc)
    if count > 0:
        print(f"OK    {count:3d} items  {feed['name']}")
    else:
        failed.append(feed)
        print(f"FAIL  {error}  {feed['name']}  {feed['url']}")

print(f"\n{len(feeds) - len(failed)} of {len(feeds)} feeds work.")
if failed:
    print("Remove the FAIL entries from feeds.json before running ingest.py.")
