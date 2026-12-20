import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_feeds_json_is_valid():
    feeds = json.loads((ROOT / "feeds.json").read_text(encoding="utf-8"))
    assert feeds
    for feed in feeds:
        for key in ("name", "publisher", "url", "category"):
            assert feed.get(key), f"{feed} is missing '{key}'"
        assert feed["url"].startswith(("http://", "https://"))
    assert len({f["url"] for f in feeds}) == len(feeds), "duplicate feed URLs"
    assert len({f["name"] for f in feeds}) == len(feeds), "duplicate feed names"
