"""
Entity Map — Interactive News Knowledge Network.
Extracts people, organizations, and places locally using spaCy NER,
adapts colors cleanly to Light/Dark mode, and lets readers inspect articles
per entity with one-click jump to Story Explainer.
"""

import json
import re
from collections import Counter, defaultdict

import streamlit as st
import streamlit.components.v1 as components

from shared import get_all_articles, relative_time
from styles import esc, get_theme_palette, render_html, safe_url

theme = st.session_state.get("theme", "light")
p = get_theme_palette(theme)

# ─── Header ───────────────────────────────────────────────────────
render_html("""
<div class="masthead" style="padding: 16px 24px;">
  <div class="masthead-top" style="margin-bottom:8px; padding-bottom:8px;">
    <span>Network Desk &nbsp;&bull;&nbsp; Local spaCy Named-Entity Recognition</span>
    <span class="badge badge-navy" style="margin:0;">Interactive Graph</span>
  </div>
  <div class="masthead-title" style="font-size: 2.05rem;">Entity Connection Map</div>
  <p class="masthead-sub">Explore which people, countries, and organizations appear together across your news archive. Hover any node to see mention counts, drag to rearrange, or inspect an entity below.</p>
</div>
""")

articles = get_all_articles()
if not articles:
    st.info("No articles indexed yet. Click **Refresh All Feeds** in the left sidebar.")
    st.stop()


@st.cache_data(ttl=300)
def extract_entity_graph(articles_fingerprint: int, urls_tuple: tuple):
    try:
        import spacy
        nlp = spacy.load("en_core_web_sm")
    except Exception:
        nlp = None

    # Fetch fresh article list aligned with cache key
    arts = get_all_articles()
    entity_counts = Counter()
    entity_types = {}
    co_occurrences = Counter()
    entity_articles = defaultdict(list)

    ignore_ents = {"reuters", "bbc", "al jazeera", "npr", "deutsche welle", "the hindu", "u.s.", "us", "uk"}

    for art in arts:
        text = f"{art.get('title', '')}. {(art.get('text', '') or '')[:550]}"
        found = set()
        if nlp:
            doc = nlp(text)
            for ent in doc.ents:
                if ent.label_ in ("PERSON", "ORG", "GPE", "LOC", "NORP"):
                    name = re.sub(r"\s+", " ", re.sub(r"['’]s$", "", ent.text.strip()))
                    if 2 < len(name) < 42 and name.lower() not in ignore_ents:
                        if name == "U.S" or name == "US":
                            continue
                        entity_counts[name] += 1
                        entity_types.setdefault(name, "GPE" if ent.label_ == "LOC" else ent.label_)
                        found.add(name)
        else:
            for w in re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", text):
                if len(w) > 3 and w.lower() not in ignore_ents:
                    entity_counts[w] += 1
                    entity_types.setdefault(w, "ORG")
                    found.add(w)

        for name in found:
            entity_articles[name].append(art)

        sorted_found = sorted(found)
        for i in range(len(sorted_found)):
            for j in range(i + 1, len(sorted_found)):
                co_occurrences[(sorted_found[i], sorted_found[j])] += 1

    return (
        dict(entity_counts),
        entity_types,
        {f"{a}|||{b}": w for (a, b), w in co_occurrences.items()},
        {k: v for k, v in entity_articles.items()},
    )


urls_key = tuple(sorted(a.get("url", "") for a in articles))
with st.spinner("Mapping people, organizations, and places..."):
    entity_counts, entity_types, co_occ_raw, entity_articles = extract_entity_graph(len(articles), urls_key)

if not entity_counts:
    st.warning("Could not extract entities from indexed articles.")
    st.stop()

# ─── Controls ─────────────────────────────────────────────────────
with st.container(border=True):
    fc1, fc2, fc3 = st.columns([2, 1, 1])
    with fc1:
        selected_types = st.multiselect(
            "Show Entity Types",
            options=["PERSON", "ORG", "GPE", "NORP"],
            default=["PERSON", "ORG", "GPE"],
            format_func=lambda x: {"PERSON": "People", "ORG": "Organizations", "GPE": "Places / Countries", "NORP": "Groups / Nationalities"}[x],
        )
    with fc2:
        min_mentions = st.slider("Min Mentions", 1, 5, 2)
    with fc3:
        max_nodes = st.slider("Max Nodes", 15, 70, 35)

filtered = [
    (name, cnt)
    for name, cnt in sorted(entity_counts.items(), key=lambda x: -x[1])
    if cnt >= min_mentions and entity_types.get(name, "ORG") in (selected_types or ["PERSON", "ORG", "GPE", "NORP"])
][:max_nodes]
top_entities = dict(filtered)

if not top_entities:
    st.info("No entities match those filters. Lower **Min Mentions** or select more entity types.")
    st.stop()

# Type counts
t_counts = Counter(entity_types.get(k, "ORG") for k in top_entities)
render_html(f"""
<div class="kpi-grid">
  <div class="kpi-card accent-red">
    <div class="kpi-label">People</div>
    <div class="kpi-value">{t_counts.get('PERSON', 0)}</div>
    <div class="kpi-sub">Leaders &amp; key figures</div>
  </div>
  <div class="kpi-card accent-blue">
    <div class="kpi-label">Organizations</div>
    <div class="kpi-value">{t_counts.get('ORG', 0)}</div>
    <div class="kpi-sub">Institutions &amp; groups</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Places</div>
    <div class="kpi-value">{t_counts.get('GPE', 0)}</div>
    <div class="kpi-sub">Countries &amp; cities</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Total Nodes Shown</div>
    <div class="kpi-value">{len(top_entities)}</div>
    <div class="kpi-sub">Out of {len(entity_counts)} extracted</div>
  </div>
</div>
""")

# ─── Newsroom Palette for vis.js ──────────────────────────────────
type_colors = {
    "PERSON": p["red"],
    "ORG": p["blue"],
    "GPE": p["navy_solid"] if theme == "light" else "#60A5FA",
    "NORP": "#64748B",
}
canvas_bg = "#FFFFFF" if theme == "light" else "#131F35"
canvas_border = p["border"]
font_color = "#0F172A" if theme == "light" else "#F1F5F9"
edge_color = "rgba(15, 41, 66, 0.22)" if theme == "light" else "rgba(148, 163, 184, 0.25)"
edge_hi = p["red"]

nodes_data = []
for ent, count in top_entities.items():
    etype = entity_types.get(ent, "ORG")
    color = type_colors.get(etype, p["blue"])
    size = min(10 + count * 2.8, 34)
    nodes_data.append({
        "id": ent,
        "label": ent,
        "size": size,
        "color": {"background": color, "border": canvas_bg, "highlight": {"background": p["red"], "border": font_color}},
        "font": {"color": font_color, "size": 12, "face": "Inter, sans-serif"},
        "title": f"{ent} ({etype}) — {count} article mention(s)",
    })

edges_data = []
for pair_key, weight in co_occ_raw.items():
    a, b = pair_key.split("|||", 1)
    if a in top_entities and b in top_entities and weight >= 1:
        edges_data.append({
            "from": a,
            "to": b,
            "width": min(1 + weight, 5),
            "color": {"color": edge_color, "highlight": edge_hi},
        })

graph_html = f"""<!DOCTYPE html>
<html>
<head>
<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
<style>
  body {{ margin: 0; padding: 0; background: {canvas_bg}; font-family: Inter, sans-serif; }}
  #net {{ width: 100%; height: 500px; border: 1px solid {canvas_border}; border-radius: 10px; background: {canvas_bg}; }}
  .legend {{ display: flex; gap: 18px; padding: 10px 4px 2px 4px; flex-wrap: wrap; align-items: center; }}
  .leg {{ display: flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 600; color: {font_color}; }}
  .dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}
</style>
</head>
<body>
  <div id="net"></div>
  <div class="legend">
    <div class="leg"><span class="dot" style="background:{type_colors['PERSON']};"></span> People</div>
    <div class="leg"><span class="dot" style="background:{type_colors['ORG']};"></span> Organizations</div>
    <div class="leg"><span class="dot" style="background:{type_colors['GPE']};"></span> Places</div>
    <div class="leg"><span class="dot" style="background:{type_colors['NORP']};"></span> Groups / Nationalities</div>
  </div>
  <script>
    var nodes = new vis.DataSet({json.dumps(nodes_data)});
    var edges = new vis.DataSet({json.dumps(edges_data)});
    var options = {{
      physics: {{
        solver: 'forceAtlas2Based',
        forceAtlas2Based: {{ gravitationalConstant: -45, springLength: 130, springConstant: 0.05, damping: 0.45, avoidOverlap: 0.65 }},
        stabilization: {{ iterations: 120 }}
      }},
      nodes: {{ shape: 'dot', borderWidth: 2 }},
      edges: {{ smooth: {{ type: 'continuous' }} }},
      interaction: {{ hover: true, tooltipDelay: 80 }}
    }};
    new vis.Network(document.getElementById('net'), {{ nodes: nodes, edges: edges }}, options);
  </script>
</body>
</html>"""

components.html(graph_html, height=548)

# ─── Entity Inspector ─────────────────────────────────────────────
render_html("""
<div class="section-head">
  <span class="section-head-bar"></span>
  <span class="section-head-title">Inspect an Entity</span>
  <span class="section-head-meta">See every story mentioning a person, place, or group</span>
</div>
""")

ic1, ic2 = st.columns([3, 1], vertical_alignment="bottom")
with ic1:
    chosen_ent = st.selectbox(
        "Select entity",
        options=list(top_entities.keys()),
        format_func=lambda k: f"{k}  ({entity_types.get(k, 'ORG')} · {top_entities[k]} mentions)",
    )
with ic2:
    if st.button("Explain This Entity →", type="primary", use_container_width=True):
        st.session_state["explainer_query"] = f"What is the latest news about {chosen_ent}?"
        st.session_state["explainer_live"] = True
        st.session_state["explainer_autorun"] = True
        st.switch_page(st.session_state["_pages"]["explainer"])

related_arts = entity_articles.get(chosen_ent, [])
for art in related_arts[:8]:
    render_html(f"""
<div class="source-card" style="padding: 11px 16px; margin-bottom: 8px;">
  <div class="source-card-top">
    <span class="badge badge-navy">{esc(art.get('source', ''))}</span>
    <span style="font-size:0.74rem; color:var(--text-muted);">{esc(relative_time(art.get('published_timestamp'), art.get('published_date', '')))}</span>
  </div>
  <div class="source-card-title" style="font-size:1rem; margin:0;"><a href="{safe_url(art.get('url'))}" target="_blank" rel="noopener">{esc(art.get('title', ''))} &nearr;</a></div>
</div>
""")
