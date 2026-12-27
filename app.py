"""
What Just Happened? — Broadcast Newsroom Edition
Unified multi-page entrypoint with shared navigation, Light/Dark theme toggle,
persistent API key across all views, and live feed refresh controls.
"""

import time
from datetime import datetime

import streamlit as st

import config
from shared import clear_article_cache, get_all_articles, get_rag_engine, get_stats
from styles import apply_theme, footer_html, icon_svg, logo_svg, render_html

st.set_page_config(
    page_title="What Just Happened? | News Explainer",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Initialize Persistent Session State ──────────────────────────
if "theme" not in st.session_state:
    st.session_state["theme"] = "light"
if "shared_gemini_api_key" not in st.session_state:
    st.session_state["shared_gemini_api_key"] = ""  # never pre-fill from server env: widget values reach the browser
if "shared_model_choice" not in st.session_state:
    st.session_state["shared_model_choice"] = config.DEFAULT_GEMINI_MODEL

# ─── Define Pages (st.navigation) ─────────────────────────────────
page_front = st.Page("views/front_page.py", title="Front Page", icon="📰", default=True)
page_explainer = st.Page("views/explainer.py", title="Story Explainer", icon="🔍")
page_compare = st.Page("views/compare.py", title="Compare Outlets", icon="⚖️")
page_entities = st.Page("views/entities.py", title="Entity Map", icon="🕸️")

st.session_state["_pages"] = {
    "front": page_front,
    "explainer": page_explainer,
    "compare": page_compare,
    "entities": page_entities,
}

# Build navigation (Streamlit handles switching cleanly)
pg = st.navigation(
    {
        "Newsroom": [page_front, page_explainer],
        "Investigate": [page_compare, page_entities],
    },
    position="sidebar",
)

# ─── Shared Sidebar Controls ──────────────────────────────────────
with st.sidebar:
    dark_on = st.toggle(
        "Dark Mode",
        value=(st.session_state["theme"] == "dark"),
        key="theme_toggle_switch",
        help="Switch between Crisp White Newsprint (default) and Broadcast Dark Navy.",
    )
    st.session_state["theme"] = "dark" if dark_on else "light"

    # Inject active theme CSS (must run after toggle updates state!)
    apply_theme(st.session_state["theme"])

    st.markdown("##### AI Briefing Key")
    api_key_val = st.text_input(
        "Google Gemini API Key",
        value=st.session_state["shared_gemini_api_key"],
        type="password",
        placeholder="Paste AIza... key",
        help="Free key from https://aistudio.google.com/app/apikey — stays saved across all pages.",
        key="sidebar_api_key_input",
    )
    st.session_state["shared_gemini_api_key"] = api_key_val

    model_idx = (
        config.GEMINI_MODELS.index(st.session_state["shared_model_choice"])
        if st.session_state["shared_model_choice"] in config.GEMINI_MODELS
        else 0
    )
    st.session_state["shared_model_choice"] = st.selectbox(
        "Gemini Model",
        options=config.GEMINI_MODELS,
        index=model_idx,
        key="sidebar_model_select",
    )

    st.markdown("---")
    st.markdown("##### News Archive")
    rag = get_rag_engine()
    article_count = len(get_all_articles())
    chunk_count = get_stats()
    render_html(f"""
<div style="background:var(--bg); border:1px solid var(--border); border-radius:8px; padding:10px 12px; margin-bottom:10px;">
  <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:var(--text-muted);">Stored Locally</div>
  <div style="font-size:1.35rem; font-weight:800; color:var(--navy); line-height:1.25;">{article_count} articles</div>
  <div style="font-size:0.74rem; color:var(--text-muted);">{chunk_count} searchable chunks</div>
</div>
""")

    if config.ADMIN_MODE and st.button("Refresh All Feeds", type="primary", use_container_width=True, key="sidebar_refresh_btn"):
        progress_bar = st.progress(0, text="Starting feed refresh...")

        def _on_progress(idx: int, total: int, feed_name: str):
            progress_bar.progress(int((idx / total) * 95), text=f"Fetching {feed_name} ({idx}/{total})...")

        new_count = rag.ingestor.run_all(progress_callback=_on_progress)
        progress_bar.progress(100, text="Done!")
        clear_article_cache()
        st.success(f"Added {new_count} new article(s).")
        time.sleep(0.8)
        st.rerun()

    st.caption("Tip: You can also search ANY breaking topic live from Front Page or Story Explainer.")
    st.caption("AI summaries can be wrong. Always check the cited sources.")

# Logo in the top-left corner (called after the theme toggle so its colours match the theme)
st.logo(logo_svg(st.session_state["theme"]), icon_image=icon_svg(), size="large")

# Run selected view, then the footer (pages that call st.stop(), such as the empty-archive screen, skip it)
pg.run()

render_html(footer_html(datetime.now().year))
