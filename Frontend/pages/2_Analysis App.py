import inspect
import pickle
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import gaussian_kde
from wordcloud import STOPWORDS, WordCloud

st.set_page_config(page_title="Market Analytics", page_icon="📊", layout="wide")

from sidebar import render_sidebar
render_sidebar()

# Paths are relative to this file, so the app works on any machine / on deploy
DATA_DIR = Path(__file__).resolve().parent.parent / "datasets"

# Newer Streamlit uses width="stretch"; older versions use use_container_width=True
STRETCH = ({"width": "stretch"} if "width" in inspect.signature(st.plotly_chart).parameters
           else {"use_container_width": True})

ACCENT = "#38bdf8"
ORANGE = "#f97316"
PALETTE = ["#38bdf8", "#7dd3fc", "#f97316", "#fbbf24", "#a78bfa", "#e2e8f0"]
BHK_ORDER = [f"{i} BHK" for i in range(1, 6)] + ["6+ BHK"]
BHK_COLORS = dict(zip(BHK_ORDER, ["#38bdf8", "#818cf8", "#a78bfa", "#f472b6", "#fb923c", "#facc15"]))

# ───────────────────────────── Styling ─────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .hero {
        background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
        padding: 2.4rem 2.2rem; border-radius: 16px; margin-bottom: 1.6rem; color: white;
    }
    .hero h1 { font-size: 2.1rem; font-weight: 700; margin: 0 0 0.35rem 0; letter-spacing: -0.4px; }
    .hero p  { font-size: 1rem; color: #a8c0cc; margin: 0; font-weight: 300; }

    .kpi {
        background: #1e293b; border: 1px solid #334155; border-radius: 12px;
        padding: 1.1rem 1.3rem; text-align: center;
    }
    .kpi-num   { font-size: 1.7rem; font-weight: 700; color: #f1f5f9; line-height: 1.2; }
    .kpi-label { font-size: 0.74rem; color: #94a3b8; margin-top: 4px; font-weight: 500;
                 text-transform: uppercase; letter-spacing: 0.6px; }

    .section-title {
        font-size: 1.25rem; font-weight: 600; color: #e2e8f0;
        border-left: 4px solid #38bdf8; padding-left: 0.75rem; margin: 2.6rem 0 0.3rem 0;
    }
    .section-sub { font-size: 0.88rem; color: #94a3b8; margin: 0 0 1rem 1.1rem; }

    .rank-card {
        background: #1e293b; border: 1px solid #334155; border-radius: 12px;
        padding: 0.9rem 1.1rem; margin-bottom: 0.9rem;
    }
    .rank-title { font-size: 0.78rem; font-weight: 600; color: #94a3b8;
                  text-transform: uppercase; letter-spacing: 0.6px; margin-bottom: 0.5rem; }
    .rank-row  { display: flex; justify-content: space-between; padding: 5px 0;
                 border-bottom: 1px solid #273449; font-size: 0.9rem; }
    .rank-row:last-child { border-bottom: none; }
    .rank-name { color: #e2e8f0; }
    .rank-val  { color: #38bdf8; font-weight: 600; }

    .insight {
        background: #0f2a3a; border-left: 4px solid #38bdf8; border-radius: 0 10px 10px 0;
        padding: 0.8rem 1.1rem; font-size: 0.9rem; color: #cbd5e1; margin-top: 0.6rem;
    }
    .insight b { color: #f1f5f9; }
    .footer { text-align: center; color: #64748b; font-size: 0.8rem; margin-top: 3rem;
              padding-top: 1.5rem; border-top: 1px solid #1e293b; }
</style>
""", unsafe_allow_html=True)


# ───────────────────────────── Helpers ─────────────────────────────
def section(title, sub=""):
    html = f'<div class="section-title">{title}</div>'
    if sub:
        html += f'<div class="section-sub">{sub}</div>'
    st.markdown(html, unsafe_allow_html=True)


def kpi(value, label):
    return f'<div class="kpi"><div class="kpi-num">{value}</div><div class="kpi-label">{label}</div></div>'


def insight(text):
    st.markdown(f'<div class="insight">{text}</div>', unsafe_allow_html=True)


def rank_card(title, frame):
    rows = "".join(
        f'<div class="rank-row"><span class="rank-name">{i}. {name.title()}</span>'
        f'<span class="rank-val">₹{val:,.0f}</span></div>'
        for i, (name, val) in enumerate(frame["price_per_sqft"].items(), 1)
    )
    st.markdown(f'<div class="rank-card"><div class="rank-title">{title}</div>{rows}</div>',
                unsafe_allow_html=True)


def style(fig, height=500, axes=True):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=13, color="#cbd5e1"),
        margin=dict(l=10, r=10, t=30, b=10), height=height,
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    if axes:
        fig.update_xaxes(gridcolor="rgba(148,163,184,0.15)", zeroline=False)
        fig.update_yaxes(gridcolor="rgba(148,163,184,0.15)", zeroline=False)
    return fig


def kde_trace(values, name, hex_color):
    xs = np.linspace(0, values.max(), 300)
    ys = gaussian_kde(values)(xs)
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return go.Scatter(x=xs, y=ys, name=name, mode="lines", fill="tozeroy",
                      line=dict(color=hex_color, width=2.5), fillcolor=f"rgba({r},{g},{b},0.25)")


def bhk_label(n):
    n = max(1, int(n))
    return f"{n} BHK" if n < 6 else "6+ BHK"


def natural_key(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


# ───────────────────────────── Data ─────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv(DATA_DIR / "data_viz1.csv").dropna(subset=["bedRoom", "price", "built_up_area"])
    df["bhk"] = df["bedRoom"].apply(bhk_label)
    with open(DATA_DIR / "features_text.pkl", "rb") as f:
        text = pickle.load(f)
    if not isinstance(text, str):
        text = " ".join(map(str, text))
    return df, text


@st.cache_data
def sector_summary(df):
    return df.groupby("sector").agg(
        price=("price", "mean"),
        price_per_sqft=("price_per_sqft", "mean"),
        built_up_area=("built_up_area", "mean"),
        latitude=("latitude", "mean"),
        longitude=("longitude", "mean"),
        listings=("price", "size"),
    )


@st.cache_data
def make_wordcloud(text):
    def color_func(word, font_size, position, orientation, random_state=None, **kwargs):
        return random_state.choice(PALETTE) if random_state else PALETTE[0]

    wc = WordCloud(
        width=1600, height=620, background_color=None, mode="RGBA",
        stopwords=STOPWORDS | {"s"}, min_font_size=10, max_words=150,
        color_func=color_func, prefer_horizontal=0.9, random_state=7,
    ).generate(text)
    return wc.to_array()


new_df, features_text = load_data()
summary = sector_summary(new_df)

# ───────────────────────────── Hero + KPIs ─────────────────────────────
st.markdown("""
<div class="hero">
    <h1>📊 Market Analytics</h1>
    <p>How prices move across sectors, sizes and configurations — explored from 3,500+ real listings.</p>
</div>
""", unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi(f"{len(new_df):,}", "Listings analysed"), unsafe_allow_html=True)
k2.markdown(kpi(f"₹{new_df['price'].median():.2f} Cr", "Median price"), unsafe_allow_html=True)
k3.markdown(kpi(f"₹{new_df['price_per_sqft'].median():,.0f}", "Median price / sq.ft"), unsafe_allow_html=True)
k4.markdown(kpi(f"{new_df['sector'].nunique()}", "Sectors covered"), unsafe_allow_html=True)

# ───────────────────────────── 1. Map ─────────────────────────────
section("Where are prices highest?",
        "Each bubble is a sector. Colour = average price per sq.ft, size = average built-up area.")

left, right = st.columns([3, 1])

ranked = summary[summary["listings"] >= 5].sort_values("price_per_sqft", ascending=False)

with left:
    lo, hi = summary["price_per_sqft"].quantile([0.05, 0.95])
    fig_map = px.scatter_map(
        summary.reset_index(),
        lat="latitude", lon="longitude",
        color="price_per_sqft", size="built_up_area", size_max=24,
        range_color=(lo, hi), color_continuous_scale="Plasma",
        center=dict(lat=28.45, lon=77.03), zoom=10, map_style="carto-darkmatter",
        hover_name="sector",
        hover_data={"price": ":.2f", "price_per_sqft": ":,.0f", "built_up_area": ":.0f",
                    "listings": True, "latitude": False, "longitude": False},
        labels={"price_per_sqft": "₹ / sq.ft", "price": "Avg price (Cr)",
                "built_up_area": "Avg area (sq.ft)", "listings": "Listings"},
    )
    st.plotly_chart(style(fig_map, height=620, axes=False), **STRETCH)

with right:
    rank_card("🔥 Priciest sectors (₹/sq.ft)", ranked.head(5))
    rank_card("💡 Most affordable sectors", ranked.tail(5).iloc[::-1])
    st.caption("Ranked among sectors with at least 5 listings.")

# ───────────────────────────── 2. Area vs Price ─────────────────────────────
section("Does size drive price?", "Every dot is a listing. Switch between flats and independent houses.")

c1, c2 = st.columns([1, 3])
with c1:
    prop = st.radio("Property type", ["Flat", "House"], horizontal=True, key="prop_type")
with c2:
    zoom_typical = st.checkbox("Focus on the typical range (hide the top 1% extremes)", value=True)

sub = new_df[new_df["property_type"] == prop.lower()]
fig_sc = px.scatter(
    sub, x="built_up_area", y="price", color="bhk", category_orders={"bhk": BHK_ORDER},
    color_discrete_map=BHK_COLORS, opacity=0.75, hover_name="sector",
    hover_data={"bhk": False, "built_up_area": ":.0f", "price": ":.2f"},
    labels={"built_up_area": "Built-up area (sq.ft)", "price": "Price (Cr)", "bhk": "Bedrooms"},
)
fig_sc.update_traces(marker=dict(size=7, line=dict(width=0)))
if zoom_typical and len(sub) > 10:
    fig_sc.update_xaxes(range=[0, sub["built_up_area"].quantile(0.99)])
    fig_sc.update_yaxes(range=[0, sub["price"].quantile(0.99)])
st.plotly_chart(style(fig_sc, height=520), **STRETCH)

clean = sub[["built_up_area", "price"]].dropna()
if len(clean) > 10:
    slope = np.polyfit(clean["built_up_area"], clean["price"], 1)[0] * 100
    corr = clean["built_up_area"].corr(clean["price"])
    insight(f"For {prop.lower()}s, every extra <b>100 sq.ft</b> adds roughly <b>₹{slope:.2f} Cr</b> "
            f"on average (correlation between area and price: <b>{corr:.2f}</b>).")

# ───────────────────────────── 3. Bedroom mix ─────────────────────────────
section("What do people actually buy?", "Share of listings by number of bedrooms.")

sectors = sorted(new_df["sector"].unique(), key=natural_key)
d1, d2 = st.columns([2, 1])

with d2:
    selected = st.selectbox("Pick a sector", ["Overall"] + sectors)
    pie_df = new_df if selected == "Overall" else new_df[new_df["sector"] == selected]
    top_bhk = pie_df["bhk"].mode().iat[0]
    st.markdown(kpi(f"{len(pie_df):,}", "Listings"), unsafe_allow_html=True)
    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    st.markdown(kpi(top_bhk, "Most common"), unsafe_allow_html=True)
    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    st.markdown(kpi(f"₹{pie_df['price'].median():.2f} Cr", "Median price"), unsafe_allow_html=True)

with d1:
    fig_pie = px.pie(
        pie_df, names="bhk", hole=0.55,
        category_orders={"bhk": BHK_ORDER}, color="bhk", color_discrete_map=BHK_COLORS,
    )
    fig_pie.update_traces(textinfo="percent+label", textposition="outside",
                          marker=dict(line=dict(color="#0e1117", width=2)))
    fig_pie.update_layout(showlegend=False)
    st.plotly_chart(style(fig_pie, height=430, axes=False), **STRETCH)

# ───────────────────────────── 4. BHK price comparison ─────────────────────────────
section("What does each extra bedroom cost?", "Price range by BHK (1–4 bedrooms). The box shows the middle 50% of listings.")

box_df = new_df[new_df["bedRoom"] <= 4]
fig_box = px.box(
    box_df, x="bhk", y="price", color="bhk",
    category_orders={"bhk": BHK_ORDER[:4]}, color_discrete_map=BHK_COLORS,
    labels={"bhk": "", "price": "Price (Cr)"},
)
fig_box.update_layout(showlegend=False)
fig_box.update_yaxes(range=[0, box_df["price"].quantile(0.98)])
st.plotly_chart(style(fig_box, height=480), **STRETCH)

medians = box_df.groupby("bhk")["price"].median().reindex(BHK_ORDER[:4]).dropna()
insight("Median price — " + " · ".join(f"<b>{k}</b>: ₹{v:.2f} Cr" for k, v in medians.items())
        + ". <i>(Extreme outliers above the 98th percentile are cropped from view.)</i>")

# ───────────────────────────── 5. Flats vs Houses ─────────────────────────────
section("Flats vs independent houses", "Smoothed price distribution for each property type.")

cap = new_df["price"].quantile(0.99)
flat_p = new_df.loc[(new_df["property_type"] == "flat") & (new_df["price"] <= cap), "price"].to_numpy()
house_p = new_df.loc[(new_df["property_type"] == "house") & (new_df["price"] <= cap), "price"].to_numpy()

if min(len(flat_p), len(house_p)) > 2 and flat_p.std() > 0 and house_p.std() > 0:
    fig_dist = go.Figure([kde_trace(flat_p, "Flat", ACCENT), kde_trace(house_p, "House", ORANGE)])
    fig_dist.update_layout(xaxis_title="Price (Cr)", yaxis_title="Density",
                           legend=dict(orientation="h", y=1.08, x=0))
    st.plotly_chart(style(fig_dist, height=460), **STRETCH)
    insight(f"Median flat: <b>₹{np.median(flat_p):.2f} Cr</b> · median house: <b>₹{np.median(house_p):.2f} Cr</b>. "
            f"Houses spread much wider — a house can cost anything from a modest plot to a luxury villa.")
else:
    st.info("Not enough listings of both types to draw the distribution.")

# ───────────────────────────── 6. Word cloud ─────────────────────────────
section("What do buyers see in the listings?", "Most frequent society features and amenities mentioned across all listings.")
st.image(make_wordcloud(features_text))

st.markdown('<div class="footer">Built by Apurba Halder · ML Real Estate System</div>', unsafe_allow_html=True)