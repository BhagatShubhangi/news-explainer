"""
Unified Broadcast Newsroom Design System.
- Default: Crisp Newsprint White + Editorial Navy Blue + Breaking Crimson Red.
- Toggleable: Broadcast Studio Dark Navy + Crisp White Ink + Blue & Crimson accents.
- Safe render_html() helper prevents Streamlit/CommonMark from EVER rendering raw HTML as code.
"""

import html as _html
import streamlit as st


def esc(value) -> str:
    """Safely escapes any dynamic value for HTML embedding."""
    return _html.escape(str(value or ""), quote=True)


def http_only(value) -> str:
    """Returns the URL if it is http(s), otherwise '#', so feeds cannot inject javascript: links."""
    url = str(value or "").strip()
    return url if url.lower().startswith(("http://", "https://")) else "#"


def safe_url(value) -> str:
    """http_only() plus HTML escaping, for use inside href=\"...\"."""
    return esc(http_only(value))


def render_html(markup: str) -> None:
    """
    Renders HTML safely in Streamlit.
    Strips leading indentation and blank lines so CommonMark NEVER mistakes
    indented HTML lines for a <pre><code> block.
    """
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def get_theme_palette(theme: str = "light") -> dict:
    if theme == "dark":
        return {
            "mode": "dark",
            "bg": "#0B1220",
            "bg_alt": "#0F192D",
            "surface": "#131F35",
            "surface_hover": "#1A2945",
            "sidebar_bg": "#0E1728",
            "border": "#22324F",
            "border_strong": "#334A73",
            "text": "#F1F5F9",
            "text_secondary": "#CBD5E1",
            "text_muted": "#94A3B8",
            "navy": "#60A5FA",
            "navy_solid": "#1E3A8A",
            "blue": "#3B82F6",
            "blue_soft": "rgba(59, 130, 246, 0.16)",
            "red": "#E63946",
            "red_soft": "rgba(230, 57, 70, 0.16)",
            "green": "#10B981",
            "green_soft": "rgba(16, 185, 129, 0.15)",
            "amber": "#F59E0B",
            "amber_soft": "rgba(245, 158, 11, 0.15)",
            "shadow": "0 2px 10px rgba(0, 0, 0, 0.35)",
            "shadow_hover": "0 8px 24px rgba(0, 0, 0, 0.45)",
            "masthead_rule": "#3B82F6",
            "button_primary_bg": "#1D4ED8",
            "button_primary_hover": "#2563EB",
            "button_primary_text": "#FFFFFF",
            "input_bg": "#0F192D",
        }
    return {
        "mode": "light",
        "bg": "#F4F6F9",
        "bg_alt": "#EBEEF3",
        "surface": "#FFFFFF",
        "surface_hover": "#F8FAFC",
        "sidebar_bg": "#FFFFFF",
        "border": "#DCE2EA",
        "border_strong": "#B6C2D2",
        "text": "#0F172A",
        "text_secondary": "#334155",
        "text_muted": "#64748B",
        "navy": "#0B2545",
        "navy_solid": "#0E233D",
        "blue": "#1D4ED8",
        "blue_soft": "#EFF6FF",
        "red": "#C8102E",
        "red_soft": "#FEF2F2",
        "green": "#047857",
        "green_soft": "#ECFDF5",
        "amber": "#B45309",
        "amber_soft": "#FFFBEB",
        "shadow": "0 1px 4px rgba(15, 23, 42, 0.06)",
        "shadow_hover": "0 6px 18px rgba(15, 23, 42, 0.10)",
        "masthead_rule": "#0B2545",
        "button_primary_bg": "#0F52A4",
        "button_primary_hover": "#1D4ED8",
        "button_primary_text": "#FFFFFF",
        "input_bg": "#FFFFFF",
    }


def logo_svg(theme: str = "light") -> str:
    """Wordmark for st.logo (top-left of the sidebar). Colours follow the active theme."""
    text, accent = ("#F1F5F9", "#E63946") if theme == "dark" else ("#0B2545", "#C8102E")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 250 36" width="250" height="36">'
        f'<rect x="0" y="4" width="4" height="28" rx="1" fill="{accent}"/>'
        '<text x="12" y="26" textLength="236" lengthAdjust="spacingAndGlyphs" '
        "font-family=\"Newsreader, Georgia, 'Times New Roman', serif\" font-size=\"21\" font-weight=\"700\" "
        f'fill="{text}">What Just Happened<tspan fill="{accent}">?</tspan></text></svg>'
    )


def icon_svg() -> str:
    """Compact mark shown when the sidebar is collapsed."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36" width="36" height="36">'
        '<rect width="36" height="36" rx="8" fill="#C8102E"/>'
        '<text x="18" y="26" text-anchor="middle" font-family="Georgia, serif" font-size="22" '
        'font-weight="700" fill="#FFFFFF">W</text></svg>'
    )


def footer_html(year: int) -> str:
    return f"""
<div class="site-footer">
  <div class="footer-brand"><span class="footer-name">What Just Happened?</span><span class="footer-tag">Independent News Desk</span></div>
  <p class="footer-note"><strong>AI-generated summaries.</strong> Briefs are written by an AI model from the articles listed as sources and can be incomplete or wrong. Check the original reports before relying on them.</p>
  <p class="footer-note"><strong>Privacy.</strong> To write a brief, your question and the matching article excerpts are sent to Google's Gemini API using your own key. With live search on, your question is also sent to Google News. Your API key is kept in this session's memory only.</p>
  <p class="footer-note"><strong>Sources.</strong> Articles come from public RSS feeds and remain the property of their publishers. This project is not affiliated with them.</p>
  <div class="footer-links"><a href="https://github.com/BhagatShubhangi/news-explainer" target="_blank" rel="noopener noreferrer">Source code</a><span>Built by Shubhangi</span><span>&copy; {year}</span></div>
</div>
"""


def apply_theme(theme: str = "light") -> dict:
    p = get_theme_palette(theme)
    css = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Newsreader:ital,opsz,wght@0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,400&display=swap');

:root {{
    --bg: {p['bg']};
    --bg-alt: {p['bg_alt']};
    --surface: {p['surface']};
    --surface-hover: {p['surface_hover']};
    --border: {p['border']};
    --border-strong: {p['border_strong']};
    --text: {p['text']};
    --text-secondary: {p['text_secondary']};
    --text-muted: {p['text_muted']};
    --navy: {p['navy']};
    --navy-solid: {p['navy_solid']};
    --blue: {p['blue']};
    --blue-soft: {p['blue_soft']};
    --red: {p['red']};
    --red-soft: {p['red_soft']};
    --green: {p['green']};
    --green-soft: {p['green_soft']};
    --amber: {p['amber']};
    --amber-soft: {p['amber_soft']};
    --shadow: {p['shadow']};
    --shadow-hover: {p['shadow_hover']};
    --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --font-serif: 'Newsreader', Georgia, 'Times New Roman', serif;
}}

/* Global app background & ink */
.stApp, [data-testid="stAppViewContainer"] {{
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: var(--font-sans) !important;
}}
[data-testid="stHeader"] {{
    background: transparent !important;
}}
.block-container {{
    padding-top: 1.4rem !important;
    padding-bottom: 3rem !important;
    max-width: 1260px !important;
}}

/* Sidebar */
section[data-testid="stSidebar"] {{
    background-color: {p['sidebar_bg']} !important;
    border-right: 1px solid var(--border) !important;
}}
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] div {{
    color: var(--text) !important;
}}
[data-testid="stSidebarNav"] a {{
    border-radius: 8px !important;
    margin: 2px 6px !important;
    padding: 8px 12px !important;
    font-weight: 600 !important;
    color: var(--text-secondary) !important;
    transition: all 0.15s ease !important;
}}
[data-testid="stSidebarNav"] a:hover {{
    background-color: var(--blue-soft) !important;
    color: var(--blue) !important;
}}
[data-testid="stSidebarNav"] a[aria-current="page"] {{
    background-color: var(--blue-soft) !important;
    color: var(--blue) !important;
    border-left: 3px solid var(--red) !important;
}}

/* Headings & body text */
h1, h2, h3, h4, h5, h6 {{
    color: var(--text) !important;
    font-family: var(--font-serif) !important;
}}
p, li, label, span {{
    color: var(--text-secondary);
}}
.stMarkdown strong {{
    color: var(--text) !important;
}}
.stMarkdown a {{
    color: var(--blue) !important;
    text-decoration: none;
}}
.stMarkdown a:hover {{
    text-decoration: underline;
}}

/* Native bordered containers become crisp editorial cards */
div[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    box-shadow: var(--shadow) !important;
}}

/* Inputs & Selectboxes */
.stTextInput input {{
    background-color: {p['input_bg']} !important;
    color: var(--text) !important;
    border: 1.5px solid var(--border-strong) !important;
    border-radius: 8px !important;
    padding: 10px 14px !important;
    font-size: 0.96rem !important;
    font-family: var(--font-sans) !important;
}}
.stTextInput input:focus {{
    border-color: var(--blue) !important;
    box-shadow: 0 0 0 3px var(--blue-soft) !important;
}}
.stTextInput input::placeholder {{
    color: var(--text-muted) !important;
}}
div[data-baseweb="select"] > div {{
    background-color: {p['input_bg']} !important;
    border-color: var(--border) !important;
    color: var(--text) !important;
    border-radius: 8px !important;
}}
div[data-baseweb="select"] span,
div[data-baseweb="select"] div {{
    color: var(--text) !important;
}}
div[data-baseweb="popover"],
ul[role="listbox"] {{
    background-color: var(--surface) !important;
    border-color: var(--border) !important;
}}
li[role="option"] {{
    background-color: var(--surface) !important;
    color: var(--text) !important;
}}
li[role="option"]:hover {{
    background-color: var(--blue-soft) !important;
    color: var(--blue) !important;
}}
[data-testid="stWidgetLabel"] p,
[data-testid="stCaptionContainer"] p {{
    color: var(--text-muted) !important;
}}

/* Buttons */
.stButton > button {{
    background-color: var(--surface) !important;
    color: var(--navy) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: 7px !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    font-family: var(--font-sans) !important;
    padding: 0.45rem 0.95rem !important;
    transition: all 0.16s ease !important;
}}
.stButton > button:hover {{
    background-color: var(--blue-soft) !important;
    border-color: var(--blue) !important;
    color: var(--blue) !important;
    transform: translateY(-1px);
}}
.stButton > button[kind="primary"] {{
    background-color: {p['button_primary_bg']} !important;
    color: {p['button_primary_text']} !important;
    border: 1px solid {p['button_primary_bg']} !important;
}}
.stButton > button[kind="primary"]:hover {{
    background-color: {p['button_primary_hover']} !important;
    border-color: {p['button_primary_hover']} !important;
    color: #FFFFFF !important;
}}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {{
    gap: 6px;
    border-bottom: 2px solid var(--border) !important;
    margin-bottom: 1rem !important;
}}
.stTabs [data-baseweb="tab"] {{
    font-family: var(--font-sans) !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    color: var(--text-muted) !important;
    padding: 10px 18px !important;
    border-radius: 6px 6px 0 0 !important;
    background: transparent !important;
}}
.stTabs [data-baseweb="tab"]:hover {{
    color: var(--navy) !important;
    background: var(--blue-soft) !important;
}}
.stTabs [aria-selected="true"] {{
    color: var(--red) !important;
    border-bottom: 3px solid var(--red) !important;
}}
.stTabs [data-baseweb="tab-highlight"] {{
    background-color: var(--red) !important;
}}

/* Expanders */
details[data-testid="stExpander"] {{
    background-color: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
}}

/* ─── Newsroom Components ─────────────────────────────────── */
.masthead {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 4px solid var(--red);
    border-bottom: 2px solid {p['masthead_rule']};
    border-radius: 10px;
    padding: 20px 26px 18px 26px;
    margin-bottom: 14px;
    box-shadow: var(--shadow);
}}
.masthead-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--text-muted);
    padding-bottom: 10px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 12px;
}}
.live-pill {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: var(--red-soft);
    color: var(--red);
    border: 1px solid rgba(200, 16, 46, 0.25);
    border-radius: 999px;
    padding: 2px 10px;
    font-size: 0.68rem;
    font-weight: 800;
    letter-spacing: 0.08em;
}}
.live-dot {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--red);
    animation: news-pulse 1.8s infinite;
}}
@keyframes news-pulse {{
    0% {{ box-shadow: 0 0 0 0 rgba(200, 16, 46, 0.55); }}
    70% {{ box-shadow: 0 0 0 6px rgba(200, 16, 46, 0); }}
    100% {{ box-shadow: 0 0 0 0 rgba(200, 16, 46, 0); }}
}}
.masthead-title {{
    font-family: var(--font-serif);
    font-size: 2.55rem;
    font-weight: 700;
    line-height: 1.08;
    color: var(--navy);
    margin: 0 0 6px 0;
    letter-spacing: -0.02em;
}}
.masthead-sub {{
    font-size: 0.96rem;
    color: var(--text-muted);
    margin: 0;
    max-width: 760px;
    line-height: 1.5;
}}

/* Breaking News Ticker */
.ticker-bar {{
    display: flex;
    align-items: center;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
    margin-bottom: 18px;
    box-shadow: var(--shadow);
}}
.ticker-label {{
    background: var(--red);
    color: #FFFFFF;
    font-size: 0.7rem;
    font-weight: 800;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    padding: 9px 14px;
    flex-shrink: 0;
}}
.ticker-viewport {{
    overflow: hidden;
    white-space: nowrap;
    flex: 1;
}}
.ticker-track {{
    display: inline-block;
    padding: 7px 0;
    animation: ticker-scroll 75s linear infinite;
}}
.ticker-track:hover {{
    animation-play-state: paused;
}}
@keyframes ticker-scroll {{
    0% {{ transform: translateX(0); }}
    100% {{ transform: translateX(-50%); }}
}}
.ticker-item {{
    display: inline-block;
    margin-right: 34px;
    font-size: 0.82rem;
    color: var(--text-secondary);
}}
.ticker-src {{
    font-weight: 800;
    color: var(--navy);
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-right: 6px;
}}
.ticker-item a {{
    color: var(--text);
    text-decoration: none;
    font-weight: 500;
}}
.ticker-item a:hover {{
    color: var(--blue);
    text-decoration: underline;
}}

/* Section headers */
.section-head {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 22px 0 12px 0;
    padding-bottom: 6px;
    border-bottom: 2px solid var(--navy);
}}
.section-head-bar {{
    width: 4px;
    height: 18px;
    background: var(--red);
    border-radius: 2px;
}}
.section-head-title {{
    font-family: var(--font-sans);
    font-size: 0.82rem;
    font-weight: 800;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--navy);
}}
.section-head-meta {{
    margin-left: auto;
    font-size: 0.76rem;
    color: var(--text-muted);
    font-weight: 500;
}}

/* KPI strip */
.kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin: 14px 0 18px 0;
}}
.kpi-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 3px solid var(--navy);
    border-radius: 8px;
    padding: 13px 16px;
    box-shadow: var(--shadow);
}}
.kpi-card.accent-red {{
    border-top-color: var(--red);
}}
.kpi-card.accent-blue {{
    border-top-color: var(--blue);
}}
.kpi-label {{
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--text-muted);
}}
.kpi-value {{
    font-size: 1.55rem;
    font-weight: 800;
    color: var(--text);
    line-height: 1.2;
    margin-top: 3px;
}}
.kpi-sub {{
    font-size: 0.74rem;
    color: var(--text-muted);
    margin-top: 2px;
}}

/* Badges */
.badge {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    margin-right: 6px;
    vertical-align: middle;
}}
.badge-navy {{
    background: var(--blue-soft);
    color: var(--blue);
    border: 1px solid rgba(29, 78, 216, 0.2);
}}
.badge-red {{
    background: var(--red-soft);
    color: var(--red);
    border: 1px solid rgba(200, 16, 46, 0.22);
}}
.badge-green {{
    background: var(--green-soft);
    color: var(--green);
    border: 1px solid rgba(4, 120, 87, 0.22);
}}
.badge-amber {{
    background: var(--amber-soft);
    color: var(--amber);
    border: 1px solid rgba(180, 83, 9, 0.22);
}}
.badge-muted {{
    background: var(--bg-alt);
    color: var(--text-muted);
    border: 1px solid var(--border);
}}

/* Story Cards */
.story-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 15px 18px;
    box-shadow: var(--shadow);
    margin-bottom: 10px;
}}
.story-headline {{
    font-family: var(--font-serif);
    font-size: 1.22rem;
    font-weight: 700;
    line-height: 1.28;
    color: var(--text);
    margin: 7px 0 6px 0;
}}
.story-headline-lg {{
    font-family: var(--font-serif);
    font-size: 1.72rem;
    font-weight: 700;
    line-height: 1.18;
    color: var(--text);
    margin: 8px 0 10px 0;
}}
.story-headline a, .story-headline-lg a {{
    color: var(--text);
    text-decoration: none;
}}
.story-headline a:hover, .story-headline-lg a:hover {{
    color: var(--blue);
}}
.story-excerpt {{
    font-size: 0.89rem;
    color: var(--text-secondary);
    line-height: 1.55;
    margin: 0;
}}
.story-meta {{
    font-size: 0.74rem;
    color: var(--text-muted);
    margin-top: 6px;
}}

/* Source Dossier Cards */
.source-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 4px solid var(--blue);
    border-radius: 8px;
    padding: 14px 18px;
    margin-bottom: 12px;
    box-shadow: var(--shadow);
}}
.source-card.outlet-b {{
    border-left-color: var(--red);
}}
.source-card-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 6px;
}}
.source-card-title {{
    font-family: var(--font-serif);
    font-size: 1.08rem;
    font-weight: 700;
    line-height: 1.3;
    margin-bottom: 6px;
}}
.source-card-title a {{
    color: var(--text);
    text-decoration: none;
}}
.source-card-title a:hover {{
    color: var(--blue);
    text-decoration: underline;
}}
.source-snippet {{
    font-size: 0.86rem;
    color: var(--text-secondary);
    line-height: 1.55;
    background: var(--bg);
    border-radius: 6px;
    padding: 10px 13px;
    margin-top: 8px;
}}
.rel-bar-bg {{
    width: 100%;
    height: 4px;
    background: var(--bg-alt);
    border-radius: 99px;
    overflow: hidden;
    margin-top: 6px;
}}
.rel-bar-fill {{
    height: 100%;
    background: linear-gradient(90deg, var(--navy), var(--blue));
    border-radius: 99px;
}}

/* Timeline */
.tl-list {{
    position: relative;
    margin: 12px 0 8px 8px;
    padding-left: 22px;
    border-left: 2px solid var(--border-strong);
}}
.tl-item {{
    position: relative;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 14px;
    box-shadow: var(--shadow);
}}
.tl-dot {{
    position: absolute;
    left: -29px;
    top: 16px;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    background: var(--red);
    border: 2px solid var(--surface);
    box-shadow: 0 0 0 2px var(--border-strong);
}}
.tl-date {{
    font-size: 0.72rem;
    font-weight: 700;
    color: var(--blue);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 3px;
}}
.tl-title {{
    font-family: var(--font-serif);
    font-size: 1.02rem;
    font-weight: 700;
    color: var(--text);
    margin-bottom: 4px;
}}
.tl-body {{
    font-size: 0.85rem;
    color: var(--text-secondary);
    line-height: 1.5;
}}
.tl-body a {{
    color: var(--blue);
    font-weight: 600;
    text-decoration: none;
}}

/* Source distribution bars */
.bar-row {{
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 9px;
}}
.bar-label {{
    width: 170px;
    font-size: 0.82rem;
    font-weight: 600;
    color: var(--text-secondary);
    text-align: right;
    flex-shrink: 0;
}}
.bar-track {{
    flex: 1;
    height: 8px;
    background: var(--bg-alt);
    border-radius: 99px;
    overflow: hidden;
}}
.bar-fill {{
    height: 100%;
    background: linear-gradient(90deg, var(--navy), var(--blue));
    border-radius: 99px;
}}
.bar-count {{
    width: 34px;
    font-size: 0.78rem;
    font-weight: 700;
    color: var(--text-muted);
}}

/* Sidebar brand box */
.brand-box {{
    border-top: 3px solid var(--red);
    border-bottom: 1px solid var(--border);
    padding: 8px 0 10px 0;
    margin-bottom: 10px;
}}
.brand-name {{
    font-family: var(--font-serif);
    font-size: 1.35rem;
    font-weight: 700;
    color: var(--navy);
    line-height: 1.1;
}}
.brand-tag {{
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--red);
    margin-top: 3px;
}}

/* Site footer */
.site-footer {{
    margin-top: 40px;
    padding: 18px 0 8px 0;
    border-top: 3px solid var(--red);
    color: var(--text-muted);
    font-size: 0.78rem;
    line-height: 1.55;
}}
.footer-brand {{
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 10px;
    margin-bottom: 8px;
}}
.footer-name {{
    font-family: var(--font-serif);
    font-size: 1.1rem;
    font-weight: 700;
    color: var(--navy);
}}
.footer-tag {{
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--red);
}}
.footer-note {{
    margin: 0 0 6px 0;
    max-width: 920px;
}}
.footer-note strong {{
    color: var(--text-secondary);
}}
.footer-links {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px 18px;
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1px solid var(--border);
}}
.footer-links a {{
    color: var(--blue) !important;
    text-decoration: none;
    font-weight: 600;
}}
.footer-links a:hover {{
    text-decoration: underline;
}}

/* Helper hint card */
.guide-strip {{
    background: var(--blue-soft);
    border: 1px solid rgba(29, 78, 216, 0.22);
    border-left: 4px solid var(--blue);
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 0.84rem;
    color: var(--text-secondary);
    margin-bottom: 14px;
}}
.guide-strip strong {{
    color: var(--navy);
}}
</style>
"""
    render_html(css)
    return p
