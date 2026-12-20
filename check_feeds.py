"""
Checks every feed in feeds.json and reports which ones work.

Usage:  python check_feeds.py            (checks feeds.json)
        python check_feeds.py other.json

Delete the entries that print FAIL, then run ingestion.
"""

import json
import socket
import sys

import feedparser

USER_AGENT = "Mozilla/5.0 (compatible; NewsExplainerBot/1.0)"
socket.setdefaulttimeout(15)

path = sys.argv[1] if len(sys.argv) > 1 else "feeds.json"
with open(path, encoding="utf-8") as fh:
    feeds = json.load(fh)

failed = []
for feed in feeds:
    parsed = feedparser.parse(feed["url"], agent=USER_AGENT)
    count = len(parsed.entries)
    status = getattr(parsed, "status", "no response")
    if count > 0:
        print(f"OK    {count:3d} items  {feed['name']}")
    else:
        failed.append(feed)
        print(f"FAIL  status={status}  {feed['name']}  {feed['url']}")

print(f"\n{len(feeds) - len(failed)} of {len(feeds)} feeds work.")
if failed:
    print("Remove the FAIL entries from feeds.json before running ingest.py.")
