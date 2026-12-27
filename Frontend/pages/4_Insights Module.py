import html
import inspect
import pickle
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Price Insights", page_icon="🧠", layout="wide")

from sidebar import render_sidebar
render_sidebar()

DATA_DIR = Path(__file__).resolve().parent.parent / "datasets"

# Newer Streamlit uses width="stretch"; older versions use use_container_width=True
STRETCH = ({"width": "stretch"} if "width" in inspect.signature(st.plotly_chart).parameters
            else {"use_container_width": True})

ACCENT, ORANGE, GREEN = "#38bdf8", "#f97316", "#34d399"
MIN_LISTINGS = 5      # sectors with fewer listings get a "treat with caution" warning

# ───────────────────────────── Styling ─────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .hero { background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
            padding: 2.2rem 2.2rem; border-radius: 16px; margin-bottom: 1.4rem; color: white; }
    .hero h1 { font-size: 2rem; font-weight: 700; margin: 0 0 0.35rem 0; letter-spacing: -0.4px; }
    .hero p  { font-size: 1rem; color: #a8c0cc; margin: 0; font-weight: 300; }

    label[data-testid="stWidgetLabel"] p { color: #cbd5e1 !important; font-size: 0.88rem !important; }

    .kpi { background: #1e293b; border: 1px solid #334155; border-radius: 12px;
            padding: 1.05rem 1.2rem; text-align: center; }
    .kpi-num   { font-size: 1.6rem; font-weight: 700; color: #f1f5f9; line-height: 1.2; }
    .kpi-label { font-size: 0.72rem; color: #94a3b8; margin-top: 4px; font-weight: 500;
                    text-transform: uppercase; letter-spacing: 0.6px; }

    .section-title { font-size: 1.15rem; font-weight: 600; color: #e2e8f0;
                        border-left: 4px solid #38bdf8; padding-left: 0.75rem; margin: 1.6rem 0 0.3rem 0; }
    .section-sub { font-size: 0.88rem; color: #94a3b8; margin: 0 0 1rem 1.1rem; }

    .result { background: #1e293b; border: 1px solid #334155; border-radius: 14px;
                padding: 1.2rem 1.4rem; text-align: center; border-top: 4px solid #38bdf8; }
    .result.up   { border-top-color: #34d399; }
    .result.down { border-top-color: #f97316; }
    .result-label { font-size: 0.74rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.6px; font-weight: 500; }
    .result-value { font-size: 2rem; font-weight: 700; color: #f1f5f9; margin: 0.25rem 0; line-height: 1.15; }
    .result.up   .result-value { color: #34d399; }
    .result.down .result-value { color: #fb923c; }
    .result-sub { font-size: 0.82rem; color: #94a3b8; }

    .insight { background: #0f2a3a; border-left: 4px solid #38bdf8; border-radius: 0 10px 10px 0;
                padding: 0.85rem 1.1rem; font-size: 0.93rem; color: #cbd5e1; margin: 0.7rem 0; line-height: 1.55; }
    .insight b { color: #f1f5f9; }
    .warn { background: #2a1f14; border-left: 4px solid #f97316; border-radius: 0 10px 10px 0;
            padding: 0.75rem 1.1rem; font-size: 0.9rem; color: #fdba74; margin: 0.7rem 0; }

    .table-wrap { border: 1px solid #334155; border-radius: 12px; overflow-x: auto; margin-top: 0.8rem; }
    table.res { width: 100%; border-collapse: collapse; font-size: 0.92rem; margin: 0 !important; }
    table.res th { background: #0f2a3a; color: #38bdf8; text-align: left; padding: 0.7rem 1rem;
                    font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.6px; }
    table.res td { padding: 0.65rem 1rem; border-top: 1px solid #273449; color: #e2e8f0; background: #1e293b; }
    .up-t { color: #34d399; font-weight: 600; }  .down-t { color: #fb923c; font-weight: 600; }
    .muted { color: #94a3b8; }

    .footer { text-align: center; color: #64748b; font-size: 0.8rem; margin-top: 3rem;
                padding-top: 1.5rem; border-top: 1px solid #1e293b; }
</style>
""", unsafe_allow_html=True)


# ───────────────────────────── Helpers ─────────────────────────────
def section(title, sub=""):
    st.markdown(f'<div class="section-title">{title}</div>' + (f'<div class="section-sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def kpi(value, label):
    return f'<div class="kpi"><div class="kpi-num">{value}</div><div class="kpi-label">{label}</div></div>'


def callout(text, warn=False):
    st.markdown(f'<div class="{"warn" if warn else "insight"}">{text}</div>', unsafe_allow_html=True)


def result_card(label, value, sub="", tone=""):
    return (f'<div class="result {tone}"><div class="result-label">{label}</div>'
            f'<div class="result-value">{value}</div><div class="result-sub">{sub}</div></div>')


def tone_of(pct):
    return "up" if pct > 0.0005 else "down" if pct < -0.0005 else ""


def fmt_pct(p):                       # p is a fraction: 0.053 -> "+5.3%"
    return f"{p * 100:+.1f}%"


def fmt_cr(x):
    return f"₹{x:,.2f} Cr"


def fmt_dcr(x):
    return f"{'+' if x >= 0 else '−'}₹{abs(x):,.2f} Cr"


def verb(pct):
    return "raises" if pct > 0.0005 else "lowers" if pct < -0.0005 else "does not change"


def natural_key(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def style(fig, height=420):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=13, color="#cbd5e1"),
        margin=dict(l=10, r=10, t=30, b=10), height=height, legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor="rgba(148,163,184,0.15)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.15)", zeroline=False)
    return fig


# ───────────────────────────── Data ─────────────────────────────
@st.cache_data
def load_assets():
    def read(name):
        with open(DATA_DIR / name, "rb") as f:
            return pickle.load(f)
    return read("insights_coef_table.pkl"), read("insights_meta.pkl"), read("insights_df.pkl")


try:
    coef_table, meta, df = load_assets()
except FileNotFoundError as e:
    st.error(f"Missing file: {Path(e.filename).name}. Run the export cells in the notebook and save the "
                f"insights_*.pkl files into {DATA_DIR}.")
    st.stop()

baseline_sector, baseline_age = meta["baseline_sector"], meta["baseline_age"]
sector_counts = df["sector"].value_counts()
median_price = float(df["price"].median())


def categorical(kind, prefix, baseline):
    rows = coef_table[coef_table["kind"] == kind]
    effects = {n[len(prefix):]: float(r["coef"]) for n, r in rows.iterrows()}
    cis = {n[len(prefix):]: (float(r["ci_low"]), float(r["ci_high"])) for n, r in rows.iterrows()}
    effects[baseline], cis[baseline] = 0.0, (0.0, 0.0)
    return effects, cis


sector_coef, sector_ci = categorical("sector", "sector_", baseline_sector)
age_coef, age_ci = categorical("age", "agePossession_", baseline_age)
sector_list = sorted(sector_coef, key=natural_key)


def category_effect(effects, cis, a, b):
    """Log-price change for moving a -> b, with a 95% range when it can be derived."""
    if a == b:
        return 0.0, 0.0, 0.0
    delta = effects[b] - effects[a]
    if a == baseline_sector or a == baseline_age:
        lo, hi = cis[b]
    elif b == baseline_sector or b == baseline_age:
        lo, hi = -cis[a][1], -cis[a][0]
    else:
        return delta, None, None
    return delta, lo, hi


def numeric_effect(col, a, b):
    d = b - a
    c = coef_table.loc[col]
    lo, hi = sorted((c["ci_low"] * d, c["ci_high"] * d))
    return float(c["coef"]) * d, float(lo), float(hi)


FEATURES = {
    "Bedrooms":      {"col": "bedRoom",         "kind": "count",  "noun": "bedroom"},
    "Bathrooms":     {"col": "bathroom",        "kind": "count",  "noun": "bathroom"},
    "Built-up area": {"col": "built_up_area",   "kind": "area"},
    "Servant room":  {"col": "servant room",    "kind": "choice", "labels": {0: "No", 1: "Yes"}},
    "Furnishing":    {"col": "furnishing_type", "kind": "choice",
                        "labels": {0: "Unfurnished", 1: "Semi-furnished", 2: "Furnished"}},
    "Luxury level":  {"col": "luxury_category", "kind": "choice", "labels": {0: "Low", 1: "Medium", 2: "High"}},
    "Property type": {"col": "property_type",   "kind": "choice", "labels": {0: "Flat", 1: "House"}},
    "Property age":  {"kind": "category",
                        "labels": {"new": "New", "old": "Old", "under construction": "Under construction"}},
}

# ───────────────────────────── Hero + KPIs ─────────────────────────────
st.markdown(f"""
<div class="hero">
    <h1>🧠 Price Insights</h1>
    <p>What really moves a property's price? A regression model trained on {meta['n_obs']:,} listings
        turns every feature into a plain-English "what if".</p>
</div>
""", unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi(f"{meta['r2'] * 100:.0f}%", "Price variation explained (R²)"), unsafe_allow_html=True)
k2.markdown(kpi(f"{meta['n_obs']:,}", "Listings analysed"), unsafe_allow_html=True)
k3.markdown(kpi(fmt_cr(median_price), "Median price"), unsafe_allow_html=True)
k4.markdown(kpi(f"{len(sector_list)}", "Sectors compared"), unsafe_allow_html=True)

section("Your starting point", "Every what-if below is applied to this price.")
s1, s2 = st.columns([1, 2])
with s1:
    base_price = st.number_input("Current price of your property (₹ Cr)", min_value=0.05, max_value=100.0,
                                    value=1.00, step=0.05, format="%.2f", key="base_price")
with s2:
    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    st.caption("Percent changes come from the model. Rupee amounts are simply that percentage applied to this price.")

tab1, tab2, tab3, tab4 = st.tabs(["🔎 What drives price", "🧪 What-if scenario",
                                    "📍 Sector comparison", "📐 Size calculator"])

# ───────────────────────────── Tab 1: drivers ─────────────────────────────
with tab1:
    section("Which features push the price up or down?",
            "Bars show the price change for a typical step up in each feature (+1 standard deviation). "
            "Faded bars are not statistically reliable.")

    NAMES = {"bedRoom": "Bedrooms", "bathroom": "Bathrooms", "built_up_area": "Built-up area",
                "servant room": "Servant room", "furnishing_type": "Furnishing", "luxury_category": "Luxury level",
                "property_type": "House (vs flat)"}
    drivers = coef_table[coef_table["kind"].isin(["numeric", "age"])].copy()
    drivers["label"] = [NAMES.get(i, f"{i.split('_', 1)[1].title()} (vs {baseline_age})"
                                    if i.startswith("agePossession_") else i) for i in drivers.index]
    drivers["pct_sd"] = np.expm1(drivers["std_coef"]) * 100
    drivers["reliable"] = drivers["p_value"] < 0.05
    drivers = drivers.sort_values("std_coef")

    fig = go.Figure(go.Bar(
        x=drivers["pct_sd"], y=drivers["label"], orientation="h",
        marker=dict(color=[GREEN if v >= 0 else ORANGE for v in drivers["pct_sd"]],
                    opacity=[1.0 if r else 0.3 for r in drivers["reliable"]]),
        customdata=np.stack([drivers["p_value"]], axis=-1),
        hovertemplate="<b>%{y}</b><br>%{x:+.1f}% per +1 SD<br>p-value %{customdata[0]:.3f}<extra></extra>",
    ))
    fig.update_layout(xaxis_title="Price change for +1 standard deviation (%)", yaxis_title="")
    st.plotly_chart(style(fig, 430), **STRETCH)

    reliable = drivers[drivers["reliable"]]
    if not reliable.empty:
        top = reliable.loc[reliable["std_coef"].abs().idxmax()]
        callout(f"<b>{top['label']}</b> is the strongest reliable driver: a typical step up changes price by "
                f"<b>{fmt_pct(np.expm1(top['std_coef']))}</b>, other things equal.")
    weak = drivers[~drivers["reliable"]]
    if not weak.empty:
        callout("No reliable effect found for: <b>" + ", ".join(weak["label"]) +
                "</b>. The data can't separate their effect from noise, so don't read much into them.", warn=True)

    section("Effect of one natural step", "A step is +1 bedroom, +100 sq.ft, one level up, and so on.")
    STEPS = [("Bedrooms", "bedRoom", 1, "+1 bedroom"), ("Bathrooms", "bathroom", 1, "+1 bathroom"),
                ("Built-up area", "built_up_area", 100, "+100 sq.ft"), ("Servant room", "servant room", 1, "Add a servant room"),
                ("Furnishing", "furnishing_type", 1, "One level up"), ("Luxury level", "luxury_category", 1, "One level up"),
                ("Property type", "property_type", 1, "Flat → house")]
    rows = ""
    for label, col, step, desc in STEPS:
        c = coef_table.loc[col]
        pct = np.expm1(c["coef"] * step)
        evidence = "✅ reliable" if c["p_value"] < 0.05 else f"⚠️ weak (p={c['p_value']:.2f})"
        rows += (f'<tr><td>{label}</td><td class="muted">{desc}</td>'
                    f'<td class="{"up-t" if pct > 0 else "down-t"}">{fmt_pct(pct)}</td>'
                    f'<td>{evidence}</td></tr>')
    for name, eff in age_coef.items():
        if name != baseline_age:
            pct = np.expm1(eff)
            rows += (f'<tr><td>Property age</td><td class="muted">{html.escape(name.title())} vs {baseline_age}</td>'
                        f'<td class="{"up-t" if pct > 0 else "down-t"}">{fmt_pct(pct)}</td><td class="muted">—</td></tr>')
    st.markdown('<div class="table-wrap"><table class="res"><thead><tr><th>Feature</th><th>Step</th>'
                f'<th>Price effect</th><th>Evidence</th></tr></thead><tbody>{rows}</tbody></table></div>',
                unsafe_allow_html=True)

# ───────────────────────────── Tab 2: what-if builder ─────────────────────────────
with tab2:
    section("Build your own scenario",
            "Pick one or more features, set the 'from' and 'to' values, and see what happens to the price.")
    chosen = st.multiselect("Features to change", list(FEATURES), default=["Bedrooms"], key="wi_features")

    total_log, results = 0.0, []
    for label in chosen:
        cfg = FEATURES[label]
        st.markdown(f"**{label}**")
        a_col, b_col = st.columns(2)

        if cfg["kind"] == "area":
            col = cfg["col"]
            lo_v, hi_v, med = float(df[col].min()), float(df[col].max()), float(round(df[col].median()))
            a = a_col.number_input("From (sq.ft)", lo_v, hi_v, med, 50.0, key=f"wi_a_{label}")
            b = b_col.number_input("To (sq.ft)", lo_v, hi_v, min(hi_v, med + 100.0), 50.0, key=f"wi_b_{label}")
            delta, lo, hi = numeric_effect(col, a, b)
            from_t, to_t, p = f"{a:,.0f} sq.ft", f"{b:,.0f} sq.ft", float(coef_table.loc[col, "p_value"])

        elif cfg["kind"] == "category":
            opts = list(cfg["labels"])
            a = a_col.selectbox("From", opts, index=0, format_func=cfg["labels"].get, key=f"wi_a_{label}")
            b = b_col.selectbox("To", opts, index=min(1, len(opts) - 1), format_func=cfg["labels"].get, key=f"wi_b_{label}")
            delta, lo, hi = category_effect(age_coef, age_ci, a, b)
            from_t, to_t, p = cfg["labels"][a], cfg["labels"][b], None

        else:
            col = cfg["col"]
            if cfg["kind"] == "count":
                opts = sorted(int(v) for v in df[col].dropna().unique())
                fmt = lambda v, n=cfg["noun"]: f"{v} {n}{'s' if v != 1 else ''}"
            else:
                opts = [v for v in cfg["labels"] if v in set(df[col].dropna().astype(int))] or list(cfg["labels"])
                fmt = cfg["labels"].get
            mid = min(range(len(opts)), key=lambda i: abs(opts[i] - df[col].median()))
            a = a_col.selectbox("From", opts, index=mid, format_func=fmt, key=f"wi_a_{label}")
            b = b_col.selectbox("To", opts, index=min(mid + 1, len(opts) - 1), format_func=fmt, key=f"wi_b_{label}")
            delta, lo, hi = numeric_effect(col, a, b)
            from_t, to_t, p = fmt(a), fmt(b), float(coef_table.loc[col, "p_value"])

        total_log += delta
        results.append(dict(label=label, from_t=from_t, to_t=to_t, delta=delta, lo=lo, hi=hi, p=p))

    if not chosen:
        st.info("👆 Select at least one feature to change.")
    else:
        total_pct = np.expm1(total_log)
        new_price = base_price * (1 + total_pct)
        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
        r1, r2, r3 = st.columns(3)
        r1.markdown(result_card("Price change", fmt_pct(total_pct), "all changes combined", tone_of(total_pct)), unsafe_allow_html=True)
        r2.markdown(result_card("Estimated new price", fmt_cr(new_price), f"from {fmt_cr(base_price)}", tone_of(total_pct)), unsafe_allow_html=True)
        r3.markdown(result_card("Difference", fmt_dcr(new_price - base_price), "per property", tone_of(total_pct)), unsafe_allow_html=True)

        rows = ""
        for r in results:
            pct = np.expm1(r["delta"])
            rng = "—" if r["lo"] is None else f"{fmt_pct(np.expm1(r['lo']))} to {fmt_pct(np.expm1(r['hi']))}"
            ev = "—" if r["p"] is None else ("✅ reliable" if r["p"] < 0.05 else f"⚠️ weak (p={r['p']:.2f})")
            rows += (f'<tr><td>{r["label"]}</td><td>{html.escape(r["from_t"])} → {html.escape(r["to_t"])}</td>'
                        f'<td class="{"up-t" if pct > 0 else "down-t" if pct < 0 else "muted"}">{fmt_pct(pct)}</td>'
                        f'<td class="muted">{rng}</td><td>{ev}</td></tr>')
        st.markdown('<div class="table-wrap"><table class="res"><thead><tr><th>Feature</th><th>Change</th>'
                    '<th>Price effect</th><th>Likely range (95%)</th><th>Evidence</th></tr></thead>'
                    f'<tbody>{rows}</tbody></table></div>', unsafe_allow_html=True)

        for r in results:
            pct = np.expm1(r["delta"])
            callout(f"Moving <b>{r['label']}</b> from <b>{html.escape(r['from_t'])}</b> to <b>{html.escape(r['to_t'])}</b> "
                    f"{verb(pct)} the price"
                    + ("" if abs(pct) <= 0.0005 else f" by <b>{fmt_pct(pct)}</b> (≈ <b>{fmt_dcr(base_price * pct)}</b>)") + ".")
        st.caption("Each effect assumes everything else stays the same. In real flats bedrooms, bathrooms and area "
                    "usually rise together, so combine them here to see the joint effect. Combined effects multiply.")

# ───────────────────────────── Tab 3: sector comparison ─────────────────────────────
with tab3:
    section("What if I move to another sector?",
            "Compares two sectors with the same flat: same size, same features, only the location changes.")

    def sector_label(s):
        return f"{s.title()}  ·  {sector_counts.get(s, 0)} listings"

    default_from = sector_list.index("sector 29") if "sector 29" in sector_list else 0
    c1, c2 = st.columns(2)
    with c1:
        from_s = st.selectbox("Your current sector", sector_list, index=default_from,
                                format_func=sector_label, key="sec_from")
    with c2:
        to_options = [s for s in sector_list if s != from_s]
        to_default = to_options.index("sector 45") if "sector 45" in to_options else 0
        to_s = st.selectbox("Move to sector", to_options, index=to_default,
                            format_func=sector_label, key="sec_to")

    delta, lo, hi = category_effect(sector_coef, sector_ci, from_s, to_s)
    pct = np.expm1(delta)
    new_price = base_price * (1 + pct)

    r1, r2, r3 = st.columns(3)
    r1.markdown(result_card("Price change", fmt_pct(pct), f"{from_s.title()} → {to_s.title()}", tone_of(pct)), unsafe_allow_html=True)
    r2.markdown(result_card(f"Estimated price in {to_s.title()}", fmt_cr(new_price), f"from {fmt_cr(base_price)}", tone_of(pct)), unsafe_allow_html=True)
    r3.markdown(result_card("Difference", fmt_dcr(new_price - base_price), "same property, new location", tone_of(pct)), unsafe_allow_html=True)

    callout(f"The same property in <b>{to_s.title()}</b> is expected to be <b>{'more' if pct > 0 else 'less'} expensive</b> "
            f"than in <b>{from_s.title()}</b> by about <b>{abs(pct) * 100:.1f}%</b> "
            f"(≈ {fmt_cr(base_price)} → {fmt_cr(new_price)})."
            + ("" if lo is None else f" Likely range: {fmt_pct(np.expm1(lo))} to {fmt_pct(np.expm1(hi))}."))
    for s in (from_s, to_s):
        if sector_counts.get(s, 0) < MIN_LISTINGS:
            callout(f"<b>{s.title()}</b> has only {sector_counts.get(s, 0)} listing(s) in the data, "
                    "so treat its estimate with caution.", warn=True)

    section(f"How other sectors compare with {from_s.title()}",
            f"Sectors with at least {MIN_LISTINGS} listings. Bars show how much more or less the same property would cost.")
    ladder = pd.DataFrame({"sector": [s for s in sector_list if s != from_s and sector_counts.get(s, 0) >= MIN_LISTINGS]})
    if ladder.empty:
        st.info("Not enough sectors with sufficient listings to compare.")
    else:
        ladder["pct"] = [np.expm1(sector_coef[s] - sector_coef[from_s]) * 100 for s in ladder["sector"]]
        ladder = ladder.sort_values("pct")
        shown = pd.concat([ladder.head(8), ladder.tail(8)]).drop_duplicates("sector")
        figl = go.Figure(go.Bar(
            x=shown["pct"], y=[s.title() for s in shown["sector"]], orientation="h",
            marker_color=[GREEN if v >= 0 else ORANGE for v in shown["pct"]],
            hovertemplate="<b>%{y}</b><br>%{x:+.1f}%<extra></extra>"))
        figl.update_layout(xaxis_title=f"Price difference vs {from_s.title()} (%)", yaxis_title="")
        st.plotly_chart(style(figl, 520), **STRETCH)

# ───────────────────────────── Tab 4: size calculator ─────────────────────────────
with tab4:
    section("What if the flat is bigger or smaller?", "Slide to change the built-up area and see the effect on price.")
    delta_sqft = st.slider("Change in built-up area (sq.ft)", -1000, 2000, 100, 50, key="area_delta")

    c = coef_table.loc["built_up_area"]
    d_log, lo, hi = numeric_effect("built_up_area", 0.0, float(delta_sqft))
    pct = np.expm1(d_log)
    new_price = base_price * (1 + pct)

    r1, r2, r3 = st.columns(3)
    r1.markdown(result_card("Price change", fmt_pct(pct), f"{delta_sqft:+,} sq.ft", tone_of(pct)), unsafe_allow_html=True)
    r2.markdown(result_card("Estimated new price", fmt_cr(new_price), f"from {fmt_cr(base_price)}", tone_of(pct)), unsafe_allow_html=True)
    r3.markdown(result_card("Difference", fmt_dcr(new_price - base_price), "per property", tone_of(pct)), unsafe_allow_html=True)

    per100 = np.expm1(c["coef"] * 100)
    if delta_sqft == 0:
        callout("No change in area, so no change in price.")
    else:
        callout(f"{'Adding' if delta_sqft > 0 else 'Removing'} <b>{abs(delta_sqft):,} sq.ft</b> {verb(pct)} the price by "
                f"<b>{fmt_pct(pct)}</b>. Likely range: {fmt_pct(np.expm1(lo))} to {fmt_pct(np.expm1(hi))}. "
                f"On average every 100 sq.ft moves the price by <b>{fmt_pct(per100)}</b>.")

    xs = np.arange(-1000, 2001, 25)
    figa = go.Figure()
    figa.add_trace(go.Scatter(x=xs, y=np.expm1(c["ci_high"] * xs) * 100, mode="lines", line=dict(width=0),
                                showlegend=False, hoverinfo="skip"))
    figa.add_trace(go.Scatter(x=xs, y=np.expm1(c["ci_low"] * xs) * 100, mode="lines", line=dict(width=0),
                                fill="tonexty", fillcolor="rgba(56,189,248,0.18)", name="95% range", hoverinfo="skip"))
    figa.add_trace(go.Scatter(x=xs, y=np.expm1(c["coef"] * xs) * 100, mode="lines", name="Expected effect",
                                line=dict(color=ACCENT, width=3),
                                hovertemplate="%{x:+,} sq.ft → %{y:+.1f}%<extra></extra>"))
    figa.add_trace(go.Scatter(x=[delta_sqft], y=[pct * 100], mode="markers", name="Your selection",
                                marker=dict(size=14, color=ORANGE, line=dict(color="white", width=2))))
    figa.update_layout(xaxis_title="Change in built-up area (sq.ft)", yaxis_title="Price change (%)")
    st.plotly_chart(style(figa, 430), **STRETCH)
    st.caption("The model assumes each extra sq.ft adds the same percentage everywhere. In practice very large flats "
                "often cost less per sq.ft, so treat big jumps as rough.")

st.markdown('<div class="footer">Built by Apurba Halder · ML Real Estate System</div>', unsafe_allow_html=True)