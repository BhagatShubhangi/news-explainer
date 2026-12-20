"""Runs the whole evaluation script with stand-in embedders to prove the harness works."""

import json

import eval_retrieval
import ingest
import rag
from tests.fake_models import FakeDense, FakeSparse


def test_harness_runs_end_to_end(monkeypatch, tmp_path):
    for module in (rag, ingest):
        monkeypatch.setattr(module, "TextEmbedding", FakeDense)
        monkeypatch.setattr(module, "SparseTextEmbedding", FakeSparse)
    out = tmp_path / "results.json"
    summary = eval_retrieval.main(["--out", str(out)])

    assert set(summary) == set(eval_retrieval.METHODS)
    for method in eval_retrieval.METHODS:
        overall = summary[method]["all"]
        assert 0.0 <= overall["mrr"] <= 1.0 and 0.0 <= overall["recall@5"] <= 1.0
    # exact-keyword queries should be easy for BM25-style matching even with fake vectors
    assert summary["sparse only"]["keyword"]["recall@5"] >= 0.8
    assert json.loads(out.read_text())["k"] == 5
