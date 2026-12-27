"""Runs app.py itself (with stand-in embedders) to check the sidebar and footer."""

import pathlib

from streamlit.testing.v1 import AppTest

import config
import ingest
import rag
import shared
from tests.fake_models import FakeDense, FakeSparse

APP = str(pathlib.Path(__file__).resolve().parent.parent / "app.py")


def run_app(monkeypatch, tmp_path, admin, with_article):
    for module in (rag, ingest):
        monkeypatch.setattr(module, "TextEmbedding", FakeDense)
        monkeypatch.setattr(module, "SparseTextEmbedding", FakeSparse)
    monkeypatch.setattr(config, "QDRANT_STORAGE_PATH", str(tmp_path))
    monkeypatch.setattr(config, "ADMIN_MODE", admin)
    shared.get_rag_engine.clear()
    if with_article:
        import time

        engine = shared.get_rag_engine()
        engine.ingestor._upsert_article(
            url="http://x/1", title="Test story about the economy", source="BBC", category="World",
            iso_date="", timestamp=time.time() - 3600,
            content="The economy grew faster than expected this quarter. " * 10,
        )
        shared.get_all_articles.clear()
    at = AppTest.from_file(APP, default_timeout=60).run()
    shared.get_rag_engine.clear()
    return at


def sidebar_buttons(at):
    return [b.label for b in at.sidebar.button]


def footer_present(at):
    return any("AI-generated summaries" in m.value for m in at.main.markdown)


def test_footer_shows_on_a_normal_page(monkeypatch, tmp_path):
    at = run_app(monkeypatch, tmp_path, admin=False, with_article=True)
    assert not at.exception
    assert footer_present(at)


def test_empty_archive_page_loads_without_error(monkeypatch, tmp_path):
    at = run_app(monkeypatch, tmp_path, admin=False, with_article=False)
    assert not at.exception


def test_refresh_button_hidden_by_default(monkeypatch, tmp_path):
    at = run_app(monkeypatch, tmp_path, admin=False, with_article=False)
    assert "Refresh All Feeds" not in sidebar_buttons(at)


def test_refresh_button_shown_in_admin_mode(monkeypatch, tmp_path):
    at = run_app(monkeypatch, tmp_path, admin=True, with_article=False)
    assert "Refresh All Feeds" in sidebar_buttons(at)


def test_sidebar_has_no_old_centered_brand_box(monkeypatch, tmp_path):
    at = run_app(monkeypatch, tmp_path, admin=False, with_article=False)
    assert not any('class="brand-box"' in m.value for m in at.sidebar.markdown)
