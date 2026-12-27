from pathlib import Path

import pandas as pd
import streamlit as st
from sidebar import (GITHUB_ICON, GITHUB_PROFILE, LINKEDIN, LINKEDIN_ICON, REPO, icon,
                        render_sidebar)

st.set_page_config(page_title="ML Real Estate System", page_icon="🏙️", layout="wide")
render_sidebar()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "datasets"

# Pages are matched by their number prefix (1_, 2_, 3_, 4_), so the rest of the file name does not matter
PAGES = [
    (1, "Price Predictor",
     "Enter a property's details and get an estimated price range in crores, from a model trained on real listings."),
    (2, "Market Analytics",
     "Explore prices by sector on a map, compare configurations and see how size and type relate to price."),
    (3, "Recommend Apartments",
     "Pick a landmark and radius, choose a nearby project and see similar ones ranked by amenities, price and location."),
    (4, "Price Insights",
     "See what moves price: the effect of bedrooms, area, sector and more, with plain-English what-if scenarios."),
]

STACK = [
    ("Data collection", ["Python", "Requests", "BeautifulSoup", "GeoPy"]),
    ("Data analysis", ["Pandas", "NumPy", "SciPy", "Statsmodels", "ydata-profiling"]),
    ("Machine learning", ["Scikit-learn", "XGBoost"]),
    ("Visualisation", ["Plotly", "Matplotlib", "Seaborn", "WordCloud"]),
    ("App and tools", ["Streamlit", "Jupyter", "Git and GitHub"]),
]

# ───────────────────────────── Styling ─────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .hero { background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
            padding: 3.2rem 2.6rem; border-radius: 16px; margin-bottom: 1.6rem; color: white; }
    .hero h1 { font-size: 2.5rem; font-weight: 700; margin: 0 0 0.6rem 0; letter-spacing: -0.6px; }
    .hero p  { font-size: 1.1rem; color: #a8c0cc; margin: 0 0 1.6rem 0; font-weight: 300; max-width: 46rem; line-height: 1.6; }
    .hero-actions { display: flex; gap: 0.8rem; flex-wrap: wrap; }

    .btn { display: inline-flex; align-items: center; gap: 0.55rem; padding: 0.6rem 1.15rem; border-radius: 10px;
           font-size: 0.92rem; font-weight: 500; text-decoration: none !important; color: #ffffff !important;
           background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.25); transition: background 0.15s; }
    .btn:hover { background: rgba(255,255,255,0.18); }
    .btn.primary { background: #38bdf8; border-color: #38bdf8; color: #0b1d2a !important; font-weight: 600; }
    .btn.primary:hover { background: #7dd3fc; }

    .kpi { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 1.2rem 1.3rem; text-align: center; }
    .kpi-num   { font-size: 1.8rem; font-weight: 700; color: #f1f5f9; line-height: 1.2; }
    .kpi-label { font-size: 0.74rem; color: #94a3b8; margin-top: 4px; font-weight: 500;
                 text-transform: uppercase; letter-spacing: 0.6px; }

    .section-title { font-size: 1.25rem; font-weight: 600; color: #e2e8f0; border-left: 4px solid #38bdf8;
                     padding-left: 0.75rem; margin: 2.8rem 0 0.3rem 0; }
    .section-sub { font-size: 0.9rem; color: #94a3b8; margin: 0 0 1.1rem 1.1rem; }

    .card { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 1.2rem 1.3rem; min-height: 168px; }
    .card-title { font-size: 1.02rem; font-weight: 600; color: #f1f5f9; margin-bottom: 0.45rem; }
    .card-text  { font-size: 0.88rem; color: #94a3b8; line-height: 1.6; }

    .grid { display: grid; gap: 1rem; }
    .grid-4 { grid-template-columns: repeat(4, 1fr); }
    .grid-3 { grid-template-columns: repeat(3, 1fr); }
    @media (max-width: 1000px) { .grid-4 { grid-template-columns: repeat(2, 1fr); } .grid-3 { grid-template-columns: 1fr; } }
    @media (max-width: 640px)  { .grid-4 { grid-template-columns: 1fr; } }

    .step-num { font-size: 0.72rem; font-weight: 600; color: #38bdf8; letter-spacing: 1px; margin-bottom: 0.45rem; }
    .panel { background: #0f2a3a; border-left: 4px solid #38bdf8; border-radius: 0 10px 10px 0; padding: 1.1rem 1.3rem; }
    .panel-title { font-size: 0.98rem; font-weight: 600; color: #f1f5f9; margin-bottom: 0.4rem; }
    .panel-text  { font-size: 0.88rem; color: #cbd5e1; line-height: 1.6; }

    .stack-row { display: flex; gap: 1.2rem; align-items: flex-start; flex-wrap: wrap; padding: 0.7rem 0; border-bottom: 1px solid #1e293b; }
    .stack-row:last-child { border-bottom: none; }
    .stack-label { width: 150px; flex-shrink: 0; font-size: 0.74rem; font-weight: 600; color: #94a3b8;
                   text-transform: uppercase; letter-spacing: 0.7px; padding-top: 7px; }
    .pills { display: flex; flex-wrap: wrap; gap: 8px; }
    .pill { background: #1e293b; border: 1px solid #334155; color: #cbd5e1; border-radius: 20px;
            padding: 5px 15px; font-size: 0.82rem; font-weight: 500; white-space: nowrap; }

    a.link-card { display: flex; align-items: center; gap: 1rem; background: #1e293b; border: 1px solid #334155;
                  border-radius: 12px; padding: 1.1rem 1.3rem; text-decoration: none !important; transition: border-color 0.15s, background 0.15s; }
    a.link-card:hover { border-color: #38bdf8; background: #223045; }
    .link-icon { color: #38bdf8; display: flex; }
    .link-title { font-size: 0.98rem; font-weight: 600; color: #f1f5f9; }
    .link-sub { font-size: 0.8rem; color: #94a3b8; word-break: break-all; }

    div[data-testid="stElementContainer"]:has(a[data-testid="stPageLink-NavLink"]),
    div[data-testid="stPageLink"], div[data-testid="stPageLink"] > div, div[data-testid="stPageLink"] a { width: 100% !important; }
    a[data-testid="stPageLink-NavLink"] { border: 1px solid #334155; border-radius: 8px; justify-content: center; margin-top: 0.6rem; width: 100%; }
    a[data-testid="stPageLink-NavLink"]:hover { border-color: #38bdf8; background: rgba(56,189,248,0.08); }
    a[data-testid="stPageLink-NavLink"] p { color: #7dd3fc; font-weight: 500; font-size: 0.88rem; }

    .note { font-size: 0.85rem; color: #94a3b8; line-height: 1.6; margin-top: 2.4rem; padding: 0.9rem 1.1rem;
            border: 1px solid #334155; border-radius: 10px; }
    .footer { text-align: center; color: #64748b; font-size: 0.8rem; margin-top: 3rem; padding-top: 1.5rem;
              border-top: 1px solid #1e293b; }
</style>
""", unsafe_allow_html=True)


# ───────────────────────────── Helpers ─────────────────────────────
def section(title, sub=""):
    st.markdown(f'<div class="section-title">{title}</div>' + (f'<div class="section-sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def kpi(value, label):
    return f'<div class="kpi"><div class="kpi-num">{value}</div><div class="kpi-label">{label}</div></div>'


def find_page(number):
    matches = sorted((BASE_DIR / "pages").glob(f"{number}_*.py"))
    return f"pages/{matches[0].name}" if matches else None


def open_page(number):
    path = find_page(number)
    try:
        if path is None:
            raise FileNotFoundError(number)
        st.page_link(path, label="Open →")
    except Exception:                       # page missing / older Streamlit: fall back to the sidebar
        st.caption("Open it from the sidebar.")


@st.cache_data
def load_stats():
    try:
        df = pd.read_csv(DATA_DIR / "data_viz1.csv")
        return f"{len(df):,}", f"{df['sector'].nunique()}"
    except Exception:
        return "3,500+", "100+"


listings, sectors = load_stats()

# ───────────────────────────── Hero ─────────────────────────────
st.markdown(f"""
<div class="hero">
    <h1>🏙️ Machine Learning Based Real Estate System</h1>
    <p>A machine learning system for the housing market. Predict prices, explore how they vary across
       sectors, find similar apartments and understand what drives value.</p>
    <div class="hero-actions">
        <a class="btn primary" href="{REPO}" target="_blank" rel="noopener noreferrer">{icon(GITHUB_ICON, 20)} View project on GitHub</a>
        <a class="btn" href="{LINKEDIN}" target="_blank" rel="noopener noreferrer">{icon(LINKEDIN_ICON, 20)} Connect on LinkedIn</a>
    </div>
</div>
""", unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi(listings, "Listings analysed"), unsafe_allow_html=True)
k2.markdown(kpi(sectors, "Sectors covered"), unsafe_allow_html=True)
k3.markdown(kpi("11", "Models compared"), unsafe_allow_html=True)
k4.markdown(kpi("~0.90", "Best cross-validated R²"), unsafe_allow_html=True)

# ───────────────────────────── Explore ─────────────────────────────
section("Explore the app", "Four tools built on the same dataset.")
for col, (number, title, text) in zip(st.columns(4), PAGES):
    with col:
        st.markdown(f'<div class="card"><div class="card-title">{title}</div><div class="card-text">{text}</div></div>',
                    unsafe_allow_html=True)
        open_page(number)

# ───────────────────────────── How it was built ─────────────────────────────
section("How it was built", "From raw listings to a working application.")
st.markdown("""
<div class="grid grid-4">
    <div class="card"><div class="step-num">STEP 1</div><div class="card-title">Data collection</div>
        <div class="card-text">Scraped project listings from 99acres: prices, areas, configurations, amenities and distances to nearby landmarks.</div></div>
    <div class="card"><div class="step-num">STEP 2</div><div class="card-title">Cleaning and features</div>
        <div class="card-text">Parsed areas, prices and furnishing details, standardised sector names and engineered luxury, floor and age categories.</div></div>
    <div class="card"><div class="step-num">STEP 3</div><div class="card-title">Modelling</div>
        <div class="card-text">Compared 11 regression algorithms with 10-fold cross-validation, then tuned the strongest ones with grid search.</div></div>
    <div class="card"><div class="step-num">STEP 4</div><div class="card-title">Application</div>
        <div class="card-text">Served through this Streamlit app: prediction, analytics, a recommender and a regression-based insights module.</div></div>
</div>
""", unsafe_allow_html=True)

# ───────────────────────────── Under the hood ─────────────────────────────
section("Under the hood", "One panel for each tool in the app.")
st.markdown("""
<div class="grid grid-4">
    <div class="panel"><div class="panel-title">Price model</div>
        <div class="panel-text">The target is log-transformed, and a scikit-learn pipeline handles encoding and scaling. Predictions are converted back to crores and shown as a range.</div></div>
    <div class="panel"><div class="panel-title">Analytics</div>
        <div class="panel-text">Interactive Plotly charts over the cleaned listings: a sector price map, bedroom mix, price distributions by property type and a word cloud of amenities.</div></div>
    <div class="panel"><div class="panel-title">Recommender</div>
        <div class="panel-text">Three cosine-similarity matrices are blended: amenities (TF-IDF), price, size and configuration, and distance to nearby landmarks.</div></div>
    <div class="panel"><div class="panel-title">Insights</div>
        <div class="panel-text">A log-linear regression turns coefficients into percentage effects on price, with 95% confidence intervals and significance tests.</div></div>
</div>
""", unsafe_allow_html=True)

# ───────────────────────────── Tech stack ─────────────────────────────
section("Tech stack", "Everything used across data collection, modelling and the app.")
rows = "".join(
    f'<div class="stack-row"><div class="stack-label">{label}</div><div class="pills">'
    + "".join(f'<span class="pill">{t}</span>' for t in items) + "</div></div>"
    for label, items in STACK
)
st.markdown(rows, unsafe_allow_html=True)

# ───────────────────────────── Connect ─────────────────────────────
section("Source code and contact", "The full code, notebooks and data pipeline are on GitHub.")
st.markdown(f"""
<div class="grid grid-3">
    <a class="link-card" href="{REPO}" target="_blank" rel="noopener noreferrer">
        <span class="link-icon">{icon(GITHUB_ICON, 22)}</span>
        <span><div class="link-title">Project Repository</div><div class="link-sub">Code, notebooks and data pipeline</div></span></a>
    <a class="link-card" href="{GITHUB_PROFILE}" target="_blank" rel="noopener noreferrer">
        <span class="link-icon">{icon(GITHUB_ICON, 22)}</span>
        <span><div class="link-title">GitHub</div><div class="link-sub">github.com/Apurba1903</div></span></a>
    <a class="link-card" href="{LINKEDIN}" target="_blank" rel="noopener noreferrer">
        <span class="link-icon">{icon(LINKEDIN_ICON, 22)}</span>
        <span><div class="link-title">LinkedIn</div><div class="link-sub">linkedin.com/in/apurba1903</div></span></a>
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="note">Estimates come from a statistical model trained on listing prices, not final sale prices. '
            'Treat them as guidance rather than a formal valuation.</div>', unsafe_allow_html=True)

st.markdown('<div class="footer">Built by Apurba Halder · ML Real Estate System</div>', unsafe_allow_html=True)