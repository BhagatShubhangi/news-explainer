import json
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "eval_data"


def load():
    docs = json.loads((DATA / "corpus.json").read_text(encoding="utf-8"))["documents"]
    queries = json.loads((DATA / "queries.json").read_text(encoding="utf-8"))["queries"]
    return {d["id"]: d for d in docs}, queries


def test_every_gold_document_exists():
    docs, queries = load()
    assert len(docs) == len({*docs})
    for q in queries:
        assert q["relevant"], q["id"]
        for doc_id in q["relevant"] + q["older_versions"]:
            assert doc_id in docs, f"{q['id']} refers to missing {doc_id}"


def test_recency_queries_have_a_newer_gold_document():
    docs, queries = load()
    recency = [q for q in queries if q["type"] == "recency"]
    assert recency
    for q in recency:
        assert q["older_versions"], q["id"]
        newest_gold = min(docs[d]["days_ago"] for d in q["relevant"])
        assert all(newest_gold < docs[d]["days_ago"] for d in q["older_versions"]), q["id"]
