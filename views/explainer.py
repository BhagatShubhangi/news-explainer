"""
Story Explainer — Hybrid RAG + Live Google News RSS Fallback.
Answers questions about ANY recent event with inline citations,
verified vs. unclear breakdown, interactive timeline scrubber, and source receipts.
"""

import time

import streamlit as st

import config
from shared import clear_article_cache, get_all_articles, get_rag_engine, relative_time
from styles import esc, http_only, render_html, safe_url

rag = get_rag_engine()

# ─── Page Header ──────────────────────────────────────────────────
render_html("""
<div class="masthead" style="padding: 16px 24px;">
  <div class="masthead-top" style="margin-bottom:8px; padding-bottom:8px;">
    <span>Analysis Desk &nbsp;&bull;&nbsp; Hybrid BM25 + Semantic Search + Live News</span>
    <span class="badge badge-navy" style="margin:0;">Cited Briefing</span>
  </div>
  <div class="masthead-title" style="font-size: 2.05rem;">Story Explainer</div>
  <p class="masthead-sub">Ask about any recent event in plain English. By default, we combine your local multi-outlet archive with live Google News search so you aren't limited to a small fixed list of headlines.</p>
</div>
""")

render_html("""
<div class="guide-strip">
  <strong>How to use:</strong> Type a topic below and click <strong>Explain Story</strong>.
  Leave <strong>Live Web News</strong> on to pull fresh global articles automatically for any topic.
  To generate the AI summary, enter your free Gemini API key in the left sidebar.
</div>
""")

# ─── Consume navigation state from other pages ────────────────────
if "explainer_query" not in st.session_state:
    st.session_state["explainer_query"] = ""
if "explainer_live" not in st.session_state:
    st.session_state["explainer_live"] = True

autorun = st.session_state.pop("explainer_autorun", False)

# ─── Search Controls ──────────────────────────────────────────────
with st.container(border=True):
    q_col, btn_col = st.columns([5, 1.3], vertical_alignment="center")
    with q_col:
        query_val = st.text_input(
            "What event would you like explained?",
            value=st.session_state["explainer_query"],
            placeholder="e.g., What's going on with France protests? / Ukraine war update / Nvidia news",
            label_visibility="collapsed",
            key="explainer_input_box",
        )
    with btn_col:
        run_btn = st.button("Explain Story", type="primary", use_container_width=True, key="explainer_run_btn")

    o1, o2, o3, o4 = st.columns([1.4, 1.2, 1.2, 1.2], vertical_alignment="center")
    with o1:
        live_search = st.toggle(
            "Fetch Live Global News",
            value=bool(st.session_state.get("explainer_live", True)),
            help="When enabled, searches Google News RSS live for this topic and adds matching articles to your archive (free, no API key needed).",
        )
    with o2:
        time_window = st.selectbox(
            "Date Range",
            options=["Any Date", "Last 24 Hours", "Last 3 Days", "Last 7 Days", "Last 30 Days"],
            index=0,
        )
    with o3:
        recency_decay = st.slider(
            "Recency Boost",
            min_value=0.0,
            max_value=0.25,
            value=0.05,
            step=0.01,
            help="Higher values prioritize the newest articles over older background reporting.",
        )
    with o4:
        top_k = st.slider("Sources to Read", min_value=5, max_value=20, value=10, step=1)

# Quick suggestion chips from actual fresh headlines
recent_arts = get_all_articles()[:4]
if recent_arts:
    st.caption("Quick picks from your latest archive:")
    chip_cols = st.columns(len(recent_arts))
    for i, (col, art) in enumerate(zip(chip_cols, recent_arts)):
        short_label = art.get("title", "")[:42] + ("…" if len(art.get("title", "")) > 42 else "")
        if col.button(short_label, key=f"exp_chip_{i}", use_container_width=True):
            st.session_state["explainer_query"] = art.get("title", "")
            st.session_state["explainer_autorun"] = True
            st.rerun()

days_map = {
    "Any Date": None,
    "Last 24 Hours": 1,
    "Last 3 Days": 3,
    "Last 7 Days": 7,
    "Last 30 Days": 30,
}
days_back = days_map[time_window]

# ─── Run Pipeline ─────────────────────────────────────────────────
active_query = (query_val or "").strip()
should_run = (run_btn or autorun) and bool(active_query)

if should_run:
    st.session_state["explainer_query"] = active_query
    st.session_state["explainer_live"] = live_search
    api_key = st.session_state.get("shared_gemini_api_key", "")
    model_name = st.session_state.get("shared_model_choice", config.DEFAULT_GEMINI_MODEL)

    spinner_msg = (
        "Searching local archive + live global news, then writing your cited brief..."
        if live_search
        else "Searching your local archive and writing your cited brief..."
    )
    with st.spinner(spinner_msg):
        t0 = time.time()
        result = rag.generate_explanation(
            query=active_query,
            days_back=days_back,
            top_k=top_k,
            time_decay_factor=recency_decay,
            api_key=api_key,
            model_name=model_name,
            live_search=live_search,
            auto_live_fallback=True,
        )
        result["elapsed"] = time.time() - t0
        result["query"] = active_query
        result["model"] = model_name
        result["days_back"] = days_back
        result["recency_decay"] = recency_decay
        if result.get("live_fetched", 0) > 0:
            clear_article_cache()
        st.session_state["last_explainer_result"] = result

# ─── Display Last Result ──────────────────────────────────────────
result = st.session_state.get("last_explainer_result")
if not result:
    st.info("Enter any news topic above or click one of the quick picks to get started.")
    st.stop()

sources = result.get("sources", [])
outlets = sorted({s.get("source", "") for s in sources if s.get("source")})
live_fetched = result.get("live_fetched", 0)

corrob_label = (
    "Strong (3+ Outlets)"
    if len(outlets) >= 3
    else ("Moderate (2 Outlets)" if len(outlets) == 2 else "Single Outlet")
)
corrob_badge = "badge-green" if len(outlets) >= 3 else ("badge-amber" if len(outlets) == 2 else "badge-red")

render_html(f"""
<div class="kpi-grid">
  <div class="kpi-card accent-blue">
    <div class="kpi-label">Sources Retrieved</div>
    <div class="kpi-value">{len(sources)}</div>
    <div class="kpi-sub">{live_fetched} newly fetched live</div>
  </div>
  <div class="kpi-card accent-red">
    <div class="kpi-label">Corroboration</div>
    <div class="kpi-value" style="font-size:1.1rem; margin-top:7px;"><span class="badge {corrob_badge}" style="font-size:0.75rem;">{esc(corrob_label)}</span></div>
    <div class="kpi-sub">{len(outlets)} distinct outlet(s)</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Response Time</div>
    <div class="kpi-value">{result.get('elapsed', 0):.2f}s</div>
    <div class="kpi-sub">Model: {esc(result.get('model', config.DEFAULT_GEMINI_MODEL))}</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Topic</div>
    <div class="kpi-value" style="font-size:0.95rem; font-weight:700; margin-top:6px;">{esc(result.get('query', '')[:42])}</div>
    <div class="kpi-sub">Grounded strictly in retrieved sources</div>
  </div>
</div>
""")

tab_brief, tab_timeline, tab_sources, tab_diag = st.tabs([
    "Summary Brief",
    "Timeline & Scrubber",
    f"Source Receipts ({len(sources)})",
    "Retrieval Diagnostics",
])

with tab_brief:
    if result.get("error"):
        err = result["error"]
        if "API key" in err:
            st.warning(err)
        else:
            st.error(err)
    if result.get("answer"):
        with st.container(border=True):
            # Native st.markdown guarantees headings, bold text, bullets & links render cleanly
            st.markdown(result["answer"])
        if result.get("invalid_citations"):
            bad = ", ".join(str(n) for n in result["invalid_citations"])
            st.warning(f"Some citations point to sources that were not retrieved (Source {bad}). Treat those claims with caution.")
        if outlets:
            badges = " ".join(f'<span class="badge badge-navy">{esc(o)}</span>' for o in outlets[:8])
            render_html(f'<div style="margin-top:8px;"><strong>Outlets cited:</strong> &nbsp;{badges}</div>')
    elif sources:
        st.caption("Preview of top retrieved articles (add your Gemini API key in the sidebar to synthesize them):")
        for i, s in enumerate(sources[:4], 1):
            with st.container(border=True):
                st.markdown(f"**[Source {i}] [{s['title']}]({http_only(s['url'])})**  \n*{s['source']} — {relative_time(None, s.get('published_date', ''))}*  \n{s['text'][:260]}…")

with tab_timeline:
    if not sources:
        st.info("No sources to build a timeline from.")
    else:
        chrono, seen_urls = [], set()
        for s in sorted(sources, key=lambda s: (not s.get("published_timestamp"), s.get("published_timestamp") or 0)):
            if s.get("url") not in seen_urls:  # one step per article, oldest first, unknown dates last
                seen_urls.add(s.get("url"))
                chrono.append(s)
        if len(chrono) > 1:
            st.markdown("##### Step through the story chronologically")
            step = st.slider(
                "Story milestone",
                min_value=1,
                max_value=len(chrono),
                value=len(chrono),
                key="explainer_tl_step",
            )
            cur = chrono[step - 1]
            cur_date = esc(cur.get("published_date", "")[:16].replace("T", " "))
            render_html(f"""
<div class="source-card outlet-b">
  <div class="source-card-top">
    <span class="badge badge-red">Step {step} of {len(chrono)}</span>
    <span class="badge badge-navy">{esc(cur.get('source', ''))}</span>
    <span style="font-size:0.76rem; color:var(--text-muted); margin-left:auto;">{cur_date} UTC</span>
  </div>
  <div class="source-card-title"><a href="{safe_url(cur.get('url'))}" target="_blank" rel="noopener">{esc(cur.get('title', ''))} &nearr;</a></div>
  <div class="source-snippet">{esc(cur.get('text', ''))}</div>
</div>
""")
        render_html("""
<div class="section-head">
  <span class="section-head-bar"></span>
  <span class="section-head-title">Full Chronological Timeline</span>
</div>
""")
        items = []
        for s in chrono:
            dt = esc(s.get("published_date", "")[:16].replace("T", " "))
            items.append(
                f'<div class="tl-item">'
                f'<span class="tl-dot"></span>'
                f'<div class="tl-date">{dt} UTC &nbsp;&bull;&nbsp; {esc(s.get("source", ""))}</div>'
                f'<div class="tl-title">{esc(s.get("title", ""))}</div>'
                f'<div class="tl-body">{esc((s.get("text", "") or "")[:240])}… '
                f'<a href="{safe_url(s.get("url"))}" target="_blank" rel="noopener">Read source &nearr;</a></div>'
                f'</div>'
            )
        render_html(f'<div class="tl-list">{"".join(items)}</div>')

with tab_sources:
    if not sources:
        st.info("No source receipts available.")
    else:
        max_sc = max(s.get("score", 0.001) for s in sources) or 0.001
        for i, s in enumerate(sources, 1):
            rel_pct = min(100, max(12, int((s.get("score", 0) / max_sc) * 100)))
            origin_badge = (
                '<span class="badge badge-red">Live Search</span>'
                if s.get("is_live")
                else '<span class="badge badge-muted">RSS Archive</span>'
            )
            dt_str = esc(s.get("published_date", "")[:10])
            render_html(f"""
<div class="source-card">
  <div class="source-card-top">
    <div>
      <span class="badge badge-navy">Source {i}</span>
      <span class="badge badge-muted">{esc(s.get('source', ''))}</span>
      {origin_badge}
    </div>
    <span style="font-size:0.75rem; color:var(--text-muted); font-weight:600;">{dt_str} &nbsp;&bull;&nbsp; {s.get('days_ago', 0)}d ago</span>
  </div>
  <div class="source-card-title"><a href="{safe_url(s.get('url'))}" target="_blank" rel="noopener">{esc(s.get('title', ''))} &nearr;</a></div>
  <div style="display:flex; justify-content:space-between; font-size:0.72rem; color:var(--text-muted); font-weight:600;">
    <span>Hybrid Score: {s.get('score', 0):.4f} (RRF: {s.get('rrf_score', 0):.4f})</span>
    <span>Query Match: {int(s.get('term_coverage', 0) * 100)}% &nbsp;&bull;&nbsp; Rank Weight: {rel_pct}%</span>
  </div>
  <div class="rel-bar-bg"><div class="rel-bar-fill" style="width:{rel_pct}%;"></div></div>
  <div class="source-snippet">{esc(s.get('text', ''))}</div>
</div>
""")

with tab_diag:
    with st.container(border=True):
        st.markdown(f"""
- **Query:** `{result.get('query', '')}`
- **Date Filter (`days_back`):** `{result.get('days_back')}`
- **Recency Decay (λ):** `{result.get('recency_decay')}`
- **Dense Embeddings:** `{config.DENSE_MODEL_NAME}` (local CPU)
- **Sparse Keyword Model:** `{config.SPARSE_MODEL_NAME}` (BM25)
- **Fusion:** Reciprocal Rank Fusion (RRF) with per-article diversity cap (`max {config.MAX_CHUNKS_PER_ARTICLE_RETRIEVAL}` chunks/article)
- **Live Search Articles Added:** `{live_fetched}`
""")
    with st.expander("Inspect exact prompt sent to Gemini"):
        st.code(result.get("prompt", ""), language="markdown")
