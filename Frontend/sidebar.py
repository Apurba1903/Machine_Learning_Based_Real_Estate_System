"""Shared sidebar for every page. Keep this file in the Frontend folder, next to Home.py."""
from pathlib import Path

import pandas as pd
import streamlit as st

GITHUB_PROFILE = "https://github.com/Apurba1903"
LINKEDIN = "https://www.linkedin.com/in/apurba1903/"
REPO = "https://github.com/Apurba1903/Machine_Learning_Based_Real_Estate_System"

DATA_DIR = Path(__file__).resolve().parent / "datasets"

GITHUB_ICON = ('<svg viewBox="0 0 24 24" width="{s}" height="{s}" fill="currentColor"><path d="M12 .297c-6.63 0-12 5.373-12 12 '
               '0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61'
               'C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 '
               '2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22'
               '-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28'
               '-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 '
               '5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 '
               '12.297c0-6.627-5.373-12-12-12"/></svg>')
LINKEDIN_ICON = ('<svg viewBox="0 0 24 24" width="{s}" height="{s}" fill="currentColor"><path d="M20.447 20.452h-3.554v-5.569c0-1.328'
                 '-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37'
                 '-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063'
                 '-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0'
                 'H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 '
                 '23.2 0 22.222 0h.003z"/></svg>')


def icon(svg, size=18):
    return svg.replace("{s}", str(size))


SIDEBAR_CSS = """
<style>
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #0f2027 0%, #0b1220 60%);
                                border-right: 1px solid #1e293b; }

    /* Brand line above the page links */
    [data-testid="stSidebarNav"]::before { content: "ML Real Estate System"; display: block;
        padding: 0.2rem 1.1rem 0.7rem; font-size: 1.05rem; font-weight: 700; color: #f1f5f9; letter-spacing: -0.2px; }

    /* Page links */
    [data-testid="stSidebarNavLink"] { border-radius: 8px; margin: 2px 0.6rem; padding: 0.5rem 0.8rem; }
    [data-testid="stSidebarNavLink"] span { color: #cbd5e1; font-weight: 500; }
    [data-testid="stSidebarNavLink"]:hover { background: rgba(56,189,248,0.10); }
    [data-testid="stSidebarNavLink"][aria-current="page"] { background: rgba(56,189,248,0.16);
                                                            box-shadow: inset 3px 0 0 #38bdf8; }
    [data-testid="stSidebarNavLink"][aria-current="page"] span { color: #7dd3fc; font-weight: 600; }

    /* Custom content */
    .sb-title { font-size: 0.7rem; font-weight: 600; color: #64748b; text-transform: uppercase;
                letter-spacing: 0.8px; margin: 1.3rem 0 0.5rem 0.2rem; }
    .sb-card { background: rgba(30,41,59,0.55); border: 1px solid #263449; border-radius: 12px; padding: 0.55rem 1rem; }
    .sb-row { display: flex; justify-content: space-between; font-size: 0.84rem; color: #94a3b8; padding: 5px 0; }
    .sb-row b { color: #f1f5f9; font-weight: 600; }
    a.sb-link { display: flex; align-items: center; gap: 0.65rem; padding: 0.5rem 0.75rem; border-radius: 8px;
                font-size: 0.88rem; font-weight: 500; color: #cbd5e1 !important; text-decoration: none !important; }
    a.sb-link:hover { background: rgba(56,189,248,0.10); color: #7dd3fc !important; }
    .sb-foot { font-size: 0.75rem; color: #64748b; margin-top: 1.4rem; padding-top: 0.9rem; border-top: 1px solid #1e293b; }
</style>
"""


@st.cache_data
def _listing_count():
    try:
        return f"{len(pd.read_csv(DATA_DIR / 'data_viz1.csv')):,}"
    except Exception:
        return "3,500+"


def render_sidebar():
    """Call once per page, straight after st.set_page_config(...)."""
    html = f"""
    {SIDEBAR_CSS}
    <div class="sb-title">At a glance</div>
    <div class="sb-card">
        <div class="sb-row"><span>Listings analysed</span><b>{_listing_count()}</b></div>
        <div class="sb-row"><span>Models compared</span><b>11</b></div>
        <div class="sb-row"><span>Best R²</span><b>~0.90</b></div>
    </div>
    <div class="sb-title">Connect</div>
    <a class="sb-link" href="{REPO}" target="_blank" rel="noopener noreferrer">{icon(GITHUB_ICON, 16)} Project Repository</a>
    <a class="sb-link" href="{GITHUB_PROFILE}" target="_blank" rel="noopener noreferrer">{icon(GITHUB_ICON, 16)} GitHub</a>
    <a class="sb-link" href="{LINKEDIN}" target="_blank" rel="noopener noreferrer">{icon(LINKEDIN_ICON, 16)} LinkedIn</a>
    <div class="sb-foot">Built by Apurba Halder</div>
    """
    html = "\n".join(line.strip() for line in html.splitlines())     # indented HTML would render as a code block
    with st.sidebar:
        st.markdown(html, unsafe_allow_html=True)