"""
Front Page — Broadcast Newsroom Edition landing hub.
Features: masthead, live breaking ticker, direct global news search bar,
lead story + top headlines, auto-clustered storylines with one-click Explain/Compare,
and source coverage breakdown.
"""

from datetime import datetime, timezone

import streamlit as st

from shared import (
    cluster_articles,
    get_all_articles,
    get_source_counts,
    get_stats,
    relative_time,
)
from styles import esc, render_html, safe_url


def _jump_to_explainer(query: str, live: bool = False):
    st.session_state["explainer_query"] = query
    st.session_state["explainer_autorun"] = True
    st.session_state["explainer_live"] = live
    st.switch_page(st.session_state["_pages"]["explainer"])


def _jump_to_compare(query: str, src_a: str = "", src_b: str = ""):
    st.session_state["compare_query"] = query
    st.session_state["compare_src_a"] = src_a
    st.session_state["compare_src_b"] = src_b
    st.session_state["compare_autorun"] = True
    st.switch_page(st.session_state["_pages"]["compare"])


articles = get_all_articles()
clusters = cluster_articles(articles, max_clusters=6)
source_counts = get_source_counts(articles)
total_chunks = get_stats()
today_label = datetime.now().strftime("%A, %B %d, %Y")

# ─── Masthead ─────────────────────────────────────────────────────
render_html(f"""
<div class="masthead">
  <div class="masthead-top">
    <span>{esc(today_label)} &nbsp;&bull;&nbsp; Global &amp; India Edition</span>
    <span class="live-pill"><span class="live-dot"></span> LIVE NEWSROOM</span>
  </div>
  <div class="masthead-title">What Just Happened?</div>
  <p class="masthead-sub">Ask about any breaking story in the world. We combine live global news search with your multi-outlet archive to deliver cited summaries, consensus vs. conflict checks, timelines, and side-by-side outlet comparisons.</p>
</div>
""")

# ─── Breaking Ticker ──────────────────────────────────────────────
if articles:
    items_html = []
    for art in articles[:18]:
        t = esc(art.get("title", "")[:95])
        s = esc(art.get("source", ""))
        u = safe_url(art.get("url"))
        items_html.append(
            f'<span class="ticker-item"><span class="ticker-src">{s}</span>'
            f'<a href="{u}" target="_blank" rel="noopener">{t}</a></span>'
        )
    track = "".join(items_html)
    render_html(f"""
<div class="ticker-bar">
  <div class="ticker-label">Breaking</div>
  <div class="ticker-viewport">
    <div class="ticker-track">{track}{track}</div>
  </div>
</div>
""")

# ─── Prominent Search Box (Hero Action) ───────────────────────────
with st.container(border=True):
    st.markdown("#### Ask about any event happening right now")
    st.caption(
        "Type any topic — even if it's not in the front page stories below, "
        "we can pull live coverage automatically via Google News RSS."
    )
    sc1, sc2 = st.columns([5, 1.3], vertical_alignment="center")
    with sc1:
        hero_q = st.text_input(
            "Ask a news question",
            placeholder="e.g., Ukraine ceasefire talks, France protests, India social media curbs, Nvidia news...",
            label_visibility="collapsed",
            key="front_hero_search",
        )
    with sc2:
        search_clicked = st.button("Explain Now →", type="primary", use_container_width=True, key="front_explain_btn")
    if search_clicked and hero_q.strip():
        _jump_to_explainer(hero_q.strip(), live=True)

# ─── KPI Strip ────────────────────────────────────────────────────
multi_count = sum(1 for c in clusters if c["multi_source"])
newest_rel = relative_time(articles[0].get("published_timestamp"), articles[0].get("published_date", "")) if articles else "—"
render_html(f"""
<div class="kpi-grid">
  <div class="kpi-card accent-red">
    <div class="kpi-label">Indexed Articles</div>
    <div class="kpi-value">{len(articles)}</div>
    <div class="kpi-sub">Unique reports on file</div>
  </div>
  <div class="kpi-card accent-blue">
    <div class="kpi-label">News Outlets</div>
    <div class="kpi-value">{len(source_counts)}</div>
    <div class="kpi-sub">Independent RSS wires</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Multi-Outlet Stories</div>
    <div class="kpi-value">{multi_count}</div>
    <div class="kpi-sub">Ready for comparison</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Latest Update</div>
    <div class="kpi-value">{esc(newest_rel)}</div>
    <div class="kpi-sub">{total_chunks} searchable chunks</div>
  </div>
</div>
""")

if not articles:
    st.info("Your news archive is empty. Click **Refresh All Feeds** in the left sidebar to pull the latest headlines.")
    st.stop()

# ─── Lead Story + Top Headlines ───────────────────────────────────
render_html("""
<div class="section-head">
  <span class="section-head-bar"></span>
  <span class="section-head-title">Top Stories</span>
  <span class="section-head-meta">Click any story to generate a full cited briefing</span>
</div>
""")

lead = articles[0]
secondary = articles[1:5]

col_lead, col_side = st.columns([1.35, 1], gap="medium")

with col_lead:
    lead_title = esc(lead.get("title", ""))
    lead_src = esc(lead.get("source", ""))
    lead_cat = esc(lead.get("category", "World"))
    lead_url = safe_url(lead.get("url"))
    lead_time = esc(relative_time(lead.get("published_timestamp"), lead.get("published_date", "")))
    lead_excerpt = esc((lead.get("text", "") or "")[:360])
    if len(lead.get("text", "") or "") > 360:
        lead_excerpt += "..."
    render_html(f"""
<div class="story-card" style="border-top: 3px solid var(--red); padding: 20px 22px;">
  <span class="badge badge-red">Lead Story</span>
  <span class="badge badge-navy">{lead_src}</span>
  <span class="badge badge-muted">{lead_cat}</span>
  <div class="story-headline-lg"><a href="{lead_url}" target="_blank" rel="noopener">{lead_title}</a></div>
  <p class="story-excerpt">{lead_excerpt}</p>
  <div class="story-meta">Published {lead_time} &nbsp;&bull;&nbsp; <a href="{lead_url}" target="_blank" rel="noopener">Read original article &nearr;</a></div>
</div>
""")
    lc1, lc2 = st.columns(2)
    with lc1:
        if st.button("Explain This Story →", type="primary", use_container_width=True, key="lead_explain"):
            _jump_to_explainer(lead.get("title", ""), live=True)
    with lc2:
        if st.button("Compare Outlets", use_container_width=True, key="lead_compare"):
            _jump_to_compare(lead.get("title", ""))

with col_side:
    for i, art in enumerate(secondary):
        t = esc(art.get("title", ""))
        s = esc(art.get("source", ""))
        u = safe_url(art.get("url"))
        tm = esc(relative_time(art.get("published_timestamp"), art.get("published_date", "")))
        render_html(f"""
<div class="story-card" style="padding: 12px 15px; margin-bottom: 6px;">
  <span class="badge badge-navy">{s}</span>
  <span class="story-meta" style="display:inline;">{tm}</span>
  <div class="story-headline" style="font-size: 1.02rem; margin: 5px 0 0 0;"><a href="{u}" target="_blank" rel="noopener">{t}</a></div>
</div>
""")
        if st.button("Explain →", key=f"sec_exp_{i}", use_container_width=False):
            _jump_to_explainer(art.get("title", ""), live=True)

# ─── Trending Storylines (Auto-Clustered) ─────────────────────────
if clusters:
    render_html("""
<div class="section-head">
  <span class="section-head-bar"></span>
  <span class="section-head-title">Developing Storylines</span>
  <span class="section-head-meta">Automatically grouped across outlets</span>
</div>
""")
    cols = st.columns(3, gap="medium")
    for idx, cl in enumerate(clusters):
        with cols[idx % 3]:
            badge_cls = "badge-red" if cl["multi_source"] else "badge-muted"
            badge_txt = f'{len(cl["sources"])} Outlets' if cl["multi_source"] else "Single Outlet"
            src_list = esc(", ".join(cl["sources"][:3]))
            if len(cl["sources"]) > 3:
                src_list += f" +{len(cl['sources']) - 3}"
            bullets = "".join(
                f'<div style="font-size:0.83rem; margin:4px 0; color:var(--text-secondary);">'
                f'&bull; <a href="{safe_url(a.get("url"))}" target="_blank" rel="noopener" '
                f'style="color:var(--text-secondary); text-decoration:none;">'
                f'{esc(a.get("title", "")[:78])}</a></div>'
                for a in cl["articles"][:2]
            )
            render_html(f"""
<div class="story-card" style="border-top: 3px solid var(--navy);">
  <span class="badge {badge_cls}">{esc(badge_txt)}</span>
  <span class="badge badge-muted">{cl['count']} Articles</span>
  <div class="story-headline" style="font-size: 1.15rem; margin: 8px 0 4px 0;">{esc(cl['topic'])}</div>
  <div class="story-meta" style="margin: 0 0 8px 0;">{src_list}</div>
  {bullets}
</div>
""")
            bc1, bc2 = st.columns(2)
            with bc1:
                if st.button("Investigate →", key=f"cl_exp_{idx}", use_container_width=True):
                    _jump_to_explainer(cl["query"], live=True)
            with bc2:
                if len(cl["sources"]) >= 2:
                    if st.button("Compare", key=f"cl_cmp_{idx}", use_container_width=True):
                        _jump_to_compare(cl["query"], cl["sources"][0], cl["sources"][1])

# ─── Wire Coverage Breakdown + Recent Dispatches ──────────────────
col_dist, col_recent = st.columns([1, 1.35], gap="large")

with col_dist:
    render_html("""
<div class="section-head">
  <span class="section-head-bar"></span>
  <span class="section-head-title">Coverage by Outlet</span>
</div>
""")
    max_c = max(source_counts.values()) if source_counts else 1
    bars_html = []
    for name, cnt in list(source_counts.items())[:10]:
        pct = (cnt / max_c) * 100
        bars_html.append(
            f'<div class="bar-row">'
            f'<div class="bar-label">{esc(name)}</div>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{pct:.1f}%;"></div></div>'
            f'<div class="bar-count">{cnt}</div>'
            f'</div>'
        )
    with st.container(border=True):
        render_html("".join(bars_html))

with col_recent:
    render_html("""
<div class="section-head">
  <span class="section-head-bar"></span>
  <span class="section-head-title">Latest Wire Dispatches</span>
</div>
""")
    rows_html = []
    for art in articles[5:13]:
        t = esc(art.get("title", ""))
        s = esc(art.get("source", ""))
        u = safe_url(art.get("url"))
        tm = esc(relative_time(art.get("published_timestamp"), art.get("published_date", "")))
        rows_html.append(
            f'<div style="padding:8px 0; border-bottom:1px solid var(--border); display:flex; gap:12px; align-items:flex-start;">'
            f'<span style="min-width:56px; font-size:0.73rem; font-weight:700; color:var(--red); padding-top:2px;">{tm}</span>'
            f'<div style="flex:1;"><a href="{u}" target="_blank" rel="noopener" style="font-weight:600; font-size:0.88rem; color:var(--text); text-decoration:none;">{t}</a>'
            f'<div style="font-size:0.72rem; color:var(--text-muted); margin-top:2px;">{s}</div></div></div>'
        )
    with st.container(border=True):
        render_html("".join(rows_html))
