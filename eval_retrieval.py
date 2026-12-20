"""
Retrieval evaluation on a small frozen fixture corpus (synthetic articles, not real news).

    python eval_retrieval.py              # default recency decay 0.05, k = 5
    python eval_retrieval.py --decay 0.1 --k 3

Compares four rankers on the same queries:
  dense only        BGE embeddings
  sparse only       BM25 keywords
  hybrid            dense + BM25 fused with Reciprocal Rank Fusion (what the app uses)
  hybrid + decay    hybrid with the exponential recency boost

Metrics: Recall@k, MRR and Hit@1, overall and per query type. Results are saved to
eval_results.json. The fixture lives in eval_data/ and is indexed into a temporary
database, so your real archive is never touched.
"""

import argparse
import json
import os
import shutil
import tempfile
import time
from collections import defaultdict
from datetime import datetime, timezone

from qdrant_client import QdrantClient, models

import config
from rag import NewsRAGEngine

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval_data")
METHODS = ["dense only", "sparse only", "hybrid", "hybrid + decay"]


def load_fixture():
    with open(os.path.join(DATA_DIR, "corpus.json"), encoding="utf-8") as fh:
        corpus = json.load(fh)["documents"]
    with open(os.path.join(DATA_DIR, "queries.json"), encoding="utf-8") as fh:
        queries = json.load(fh)["queries"]
    return corpus, queries


def build_engine(db_path, corpus):
    engine = NewsRAGEngine(client=QdrantClient(path=db_path))
    ingestor = engine.ingestor  # creates the collection
    now = time.time()
    for doc in corpus:
        ts = now - doc["days_ago"] * 86400
        ingestor._upsert_article(
            url=f"fixture://{doc['id']}",
            title=doc["title"],
            source=doc["source"],
            category="Fixture",
            iso_date=datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(),
            timestamp=ts,
            content=doc["text"],
            is_live=False,
            feed=doc["source"],
        )
    return engine


def _doc_ids(urls):
    seen, ids = set(), []
    for url in urls:
        doc_id = url.replace("fixture://", "")
        if doc_id not in seen:
            seen.add(doc_id)
            ids.append(doc_id)
    return ids


def rank_dense(engine, query):
    vector = list(engine.dense_model.embed([query]))[0].tolist()
    res = engine.client.query_points(
        config.COLLECTION_NAME, query=vector, using="dense", limit=20, with_payload=True
    )
    return _doc_ids(p.payload["url"] for p in res.points)


def rank_sparse(engine, query):
    sp = list(engine.sparse_model.embed([query]))[0]
    res = engine.client.query_points(
        config.COLLECTION_NAME,
        query=models.SparseVector(indices=sp.indices.tolist(), values=sp.values.tolist()),
        using="sparse",
        limit=20,
        with_payload=True,
    )
    return _doc_ids(p.payload["url"] for p in res.points)


def rank_hybrid(engine, query, decay):
    chunks = engine.retrieve(query, top_k=10, time_decay_factor=decay)
    return _doc_ids(c["url"] for c in chunks)


def score(ranking, relevant, k):
    hits = [d for d in ranking[:k] if d in relevant]
    recall = len(hits) / len(relevant)
    rr = next((1.0 / (i + 1) for i, d in enumerate(ranking[:10]) if d in relevant), 0.0)
    hit1 = 1.0 if ranking and ranking[0] in relevant else 0.0
    return recall, rr, hit1


def evaluate(engine, queries, decay, k):
    rankers = {
        "dense only": lambda q: rank_dense(engine, q),
        "sparse only": lambda q: rank_sparse(engine, q),
        "hybrid": lambda q: rank_hybrid(engine, q, 0.0),
        "hybrid + decay": lambda q: rank_hybrid(engine, q, decay),
    }
    rows = defaultdict(lambda: defaultdict(list))  # method -> type -> [(recall, rr, hit1)]
    for item in queries:
        relevant = set(item["relevant"])
        for method, ranker in rankers.items():
            result = score(ranker(item["query"]), relevant, k)
            rows[method][item["type"]].append(result)
            rows[method]["all"].append(result)
    return rows


def summarise(rows, k):
    out = {}
    for method in METHODS:
        out[method] = {}
        for group, results in rows[method].items():
            n = len(results)
            out[method][group] = {
                "n": n,
                f"recall@{k}": round(sum(r[0] for r in results) / n, 3),
                "mrr": round(sum(r[1] for r in results) / n, 3),
                "hit@1": round(sum(r[2] for r in results) / n, 3),
            }
    return out


def print_report(summary, k, decay):
    print(f"\nRetrieval evaluation  (k={k}, decay={decay}, queries={summary['hybrid']['all']['n']})\n")
    print(f"{'method':<16}{'Recall@' + str(k):>10}{'MRR':>8}{'Hit@1':>8}")
    for method in METHODS:
        s = summary[method]["all"]
        print(f"{method:<16}{s[f'recall@{k}']:>10.3f}{s['mrr']:>8.3f}{s['hit@1']:>8.3f}")
    print("\nMRR by query type")
    groups = [g for g in ("keyword", "paraphrase", "recency", "mixed") if g in summary["hybrid"]]
    print(f"{'method':<16}" + "".join(f"{g:>12}" for g in groups))
    for method in METHODS:
        print(f"{method:<16}" + "".join(f"{summary[method][g]['mrr']:>12.3f}" for g in groups))
    print("\nRecency queries, Hit@1 (is the newest article ranked first?)")
    for method in METHODS:
        print(f"  {method:<16}{summary[method]['recency']['hit@1']:.3f}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--decay", type=float, default=0.05, help="recency decay for the 'hybrid + decay' ranker")
    parser.add_argument("--k", type=int, default=5, help="cut-off for Recall@k")
    parser.add_argument("--out", default="eval_results.json")
    args = parser.parse_args(argv)

    corpus, queries = load_fixture()
    tmp = tempfile.mkdtemp(prefix="eval_db_")
    try:
        engine = build_engine(tmp, corpus)
        summary = summarise(evaluate(engine, queries, args.decay, args.k), args.k)
        engine.client.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print_report(summary, args.k, args.decay)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump({"k": args.k, "decay": args.decay, "results": summary}, fh, indent=2)
    print(f"\nSaved {args.out}")
    return summary


if __name__ == "__main__":
    main()
