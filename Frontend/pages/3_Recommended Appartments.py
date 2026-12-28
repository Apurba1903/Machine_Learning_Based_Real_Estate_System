import html
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Recommend Apartments", page_icon="📍", layout="wide")

from sidebar import render_sidebar
render_sidebar()

# Paths are relative to this file, so the app works on any machine
DATA_DIR = Path(__file__).resolve().parent.parent / "datasets"
FILLED = 54000            # value used earlier to fill "not listed near this landmark"
WEIGHTS = (0.5, 0.8, 1.0)  # similarity blend: amenities, price / size / configuration, nearby landmarks
TOP_RESULTS = 10          # nearest projects shown for the chosen landmark

# ───────────────────────────── Styling ─────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .hero { background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
            padding: 2.2rem 2.2rem; border-radius: 16px; margin-bottom: 1.6rem; color: white; }
    .hero h1 { font-size: 2rem; font-weight: 700; margin: 0 0 0.35rem 0; letter-spacing: -0.4px; }
    .hero p  { font-size: 1rem; color: #a8c0cc; margin: 0; font-weight: 300; }

    label[data-testid="stWidgetLabel"] p { color: #cbd5e1 !important; font-size: 0.88rem !important; }

    .kpi { background: #1e293b; border: 1px solid #334155; border-radius: 12px;
           padding: 1.1rem 1.3rem; text-align: center; }
    .kpi-num   { font-size: 1.7rem; font-weight: 700; color: #f1f5f9; line-height: 1.2; }
    .kpi-label { font-size: 0.74rem; color: #94a3b8; margin-top: 4px; font-weight: 500;
                 text-transform: uppercase; letter-spacing: 0.6px; }
    .kpi.zero .kpi-num { color: #f97316; }

    .section-title { font-size: 1.15rem; font-weight: 600; color: #e2e8f0;
                     border-left: 4px solid #38bdf8; padding-left: 0.75rem; margin: 2rem 0 0.3rem 0; }
    .section-sub { font-size: 0.88rem; color: #94a3b8; margin: 0 0 1rem 1.1rem; }

    .table-wrap { max-height: 560px; overflow-y: auto; border: 1px solid #334155; border-radius: 12px; }
    table.res { width: 100%; border-collapse: collapse; font-size: 0.93rem; margin: 0 !important; }
    table.res th { position: sticky; top: 0; background: #0f2a3a; color: #38bdf8; text-align: left;
                   padding: 0.75rem 1rem; font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.6px; }
    table.res td { padding: 0.7rem 1rem; border-top: 1px solid #273449; color: #e2e8f0; background: #1e293b; }
    table.res tr:hover td { background: #243449; }
    td.rank { color: #64748b; width: 56px; }
    td.dist { color: #38bdf8; font-weight: 600; white-space: nowrap; width: 120px; }
    td.muted { color: #94a3b8; white-space: nowrap; width: 150px; }
    td.bar  { width: 28%; }
    .bar-bg   { background: #0f172a; border-radius: 6px; height: 8px; }
    .bar-fill { background: linear-gradient(90deg, #38bdf8, #818cf8); border-radius: 6px; height: 8px; }

    .insight { background: #0f2a3a; border-left: 4px solid #38bdf8; border-radius: 0 10px 10px 0;
               padding: 0.85rem 1.1rem; font-size: 0.93rem; color: #cbd5e1; margin: 0.9rem 0; line-height: 1.55; }
    .insight b { color: #f1f5f9; }
    .empty { background: #2a1f14; border: 1px solid #7c4a1d; border-radius: 12px;
             padding: 1.2rem 1.4rem; color: #fdba74; font-size: 0.95rem; line-height: 1.6; }
    .empty b { color: #fed7aa; }
    .footer { text-align: center; color: #64748b; font-size: 0.8rem; margin-top: 3rem;
              padding-top: 1.5rem; border-top: 1px solid #1e293b; }
</style>
""", unsafe_allow_html=True)


# ───────────────────────────── Helpers ─────────────────────────────
def section(title, sub=""):
    st.markdown(f'<div class="section-title">{title}</div>' + (f'<div class="section-sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def kpi(value, label, zero=False):
    return (f'<div class="kpi{" zero" if zero else ""}"><div class="kpi-num">{value}</div>'
            f'<div class="kpi-label">{label}</div></div>')


def fmt_dist(meters):
    return f"{int(round(meters))} m" if meters < 1000 else f"{meters / 1000:.1f} km"


def nearest_table(series, radius_m):
    rows = ""
    for i, (name, meters) in enumerate(series.items(), 1):
        pct = max(4, 100 * (1 - meters / radius_m))       # closer = longer bar
        rows += (f'<tr><td class="rank">{i}</td><td>{html.escape(str(name))}</td>'
                 f'<td class="dist">{fmt_dist(meters)}</td>'
                 f'<td class="bar"><div class="bar-bg"><div class="bar-fill" style="width:{pct:.0f}%"></div></div></td></tr>')
    return ('<div class="table-wrap"><table class="res"><thead><tr><th>#</th><th>Property</th>'
            f'<th>Distance</th><th>Proximity</th></tr></thead><tbody>{rows}</tbody></table></div>')


def similar_table(names, match, landmark_dist, landmark):
    rows = ""
    for i, (name, m, d) in enumerate(zip(names, match, landmark_dist), 1):
        away = "Not nearby" if (pd.isna(d) or d == FILLED) else fmt_dist(d)
        rows += (f'<tr><td class="rank">{i}</td><td>{html.escape(str(name))}</td>'
                 f'<td class="dist">{m * 100:.0f}%</td>'
                 f'<td class="bar"><div class="bar-bg"><div class="bar-fill" style="width:{max(4, m * 100):.0f}%"></div></div></td>'
                 f'<td class="muted">{away}</td></tr>')
    return ('<div class="table-wrap"><table class="res"><thead><tr><th>#</th><th>Property</th><th>Similarity</th>'
            f'<th></th><th>From {html.escape(str(landmark))}</th></tr></thead><tbody>{rows}</tbody></table></div>')


def pick_project(options, distance_of):
    """Radio list of the nearby projects; nothing is selected until the user chooses one."""
    args = dict(label="Select a project", options=options, key="pick_project",
                format_func=lambda n: f"{n}  ·  {fmt_dist(distance_of[n])}")
    try:
        return st.radio(index=None, **args)
    except Exception:                      # older Streamlit versions cannot start with no selection
        return st.radio(**args)


# ───────────────────────────── Data ─────────────────────────────
@st.cache_resource
def load_assets():
    def read(name):
        with open(DATA_DIR / name, "rb") as f:
            return pickle.load(f)
    location_df = read("location_distance.pkl")
    sims = [np.asarray(read(f"cosine_sim{i}.pkl"), dtype=float) for i in (1, 2, 3)]
    combined = sum(w * s for w, s in zip(WEIGHTS, sims))
    off_diagonal = combined[~np.eye(len(combined), dtype=bool)]
    typical = float(np.clip(np.median(off_diagonal) / sum(WEIGHTS), 0, 1) * 100)   # score of a typical pair
    return location_df, combined, typical


try:
    location_df, similarity, typical_pair = load_assets()
except FileNotFoundError as e:
    st.error(f"Missing file: {Path(e.filename).name}. Save it into {DATA_DIR} and reload.")
    st.stop()

if similarity.shape[0] != len(location_df):
    st.error("The similarity matrices and the location table have a different number of properties. "
             "Export them again from the same dataframe.")
    st.stop()

names = location_df.index
usable = location_df.columns[location_df.lt(FILLED).any()]      # landmarks with at least one nearby property
landmarks = sorted(usable, key=lambda s: str(s).lower())

# ───────────────────────────── Page ─────────────────────────────
st.markdown("""
<div class="hero">
    <h1>📍 Find Apartments Near a Landmark</h1>
    <p>Pick a metro station, hospital, mall or school, choose a nearby project, and see similar ones.</p>
</div>
""", unsafe_allow_html=True)

c1, c2 = st.columns([2, 1])
with c1:
    selected_location = st.selectbox("Landmark", [""] + landmarks, key="landmark",
                                     format_func=lambda x: "Select a landmark…" if x == "" else x)
with c2:
    radius = st.slider("Radius (km)", min_value=0.5, max_value=30.0, value=5.0, step=0.5, key="radius")

if not selected_location:
    st.info("👆 Choose a landmark to see nearby projects.")
else:
    distances = location_df[selected_location]
    distances = distances[distances.notna() & (distances != FILLED)]          # drop "not listed" entries
    result = distances[distances < radius * 1000].sort_values()
    top = result.head(TOP_RESULTS)

    k1, k2, k3 = st.columns(3)
    k1.markdown(kpi(len(result), "Properties found", zero=result.empty), unsafe_allow_html=True)
    k2.markdown(kpi(fmt_dist(result.iloc[0]) if not result.empty else "—", "Nearest"), unsafe_allow_html=True)
    k3.markdown(kpi(fmt_dist(result.mean()) if not result.empty else "—", "Average distance"), unsafe_allow_html=True)

    if result.empty:
        hint = ""
        if not distances.empty:
            hint = (f"The nearest listed project is <b>{fmt_dist(distances.min())}</b> away. "
                    f"Try a radius of at least <b>{distances.min() / 1000 + 0.5:.1f} km</b>.")
        st.markdown(
            f'<div class="section-title">Results</div>'
            f'<div class="empty"><b>0 properties</b> within {radius:g} km of <b>{html.escape(selected_location)}</b>. {hint}</div>',
            unsafe_allow_html=True)
    else:
        # ── Step 1: nearest projects ──
        shown_note = (f"Showing the nearest {len(top)} of {len(result)} projects."
                      if len(result) > len(top) else f"All {len(result)} projects shown.")
        section(f"Projects within {radius:g} km of {html.escape(selected_location)}", shown_note)
        st.markdown(nearest_table(top, radius * 1000), unsafe_allow_html=True)

        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
        export = pd.DataFrame({"Property": result.index, "Distance (km)": (result.values / 1000).round(2)})
        st.download_button(f"Download all {len(result)} results (CSV)", export.to_csv(index=False).encode("utf-8"),
                           file_name=f"near_{selected_location}.csv", mime="text/csv")

        # ── Step 2: choose one project ──
        section("Pick a project to see similar ones",
                "Similarity combines amenities, price and size, and nearby landmarks.")
        distance_of = dict(zip(top.index, top.values))
        r1, r2 = st.columns([3, 1])
        with r1:
            pick = pick_project(list(top.index), distance_of)
        with r2:
            n_rec = st.slider("Similar projects to show", 5, 25, 10, key="n_rec")

        # ── Step 3: recommendations ──
        if pick:
            idx = int(np.flatnonzero(names == pick)[0])
            scores = similarity[idx]
            order = np.argsort(-scores, kind="stable")
            order = order[order != idx][:n_rec]
            match = np.clip(scores[order] / sum(WEIGHTS), 0, 1)               # 100% = identical on every measure
            landmark_dist = location_df[selected_location].to_numpy()[order]

            section(f"Projects similar to {html.escape(str(pick))}",
                    f"Top {len(order)} matches across all projects, with their distance from {html.escape(selected_location)}.")
            st.markdown(similar_table(names[order], match, landmark_dist, selected_location), unsafe_allow_html=True)

            st.caption(f"Similarity is out of a perfect 100% (identical on every measure). A typical pair of projects "
                       f"scores about {typical_pair:.0f}%, so the top matches stand well clear of the rest.")

            best = names[order[0]]
            st.markdown(f'<div class="insight">Closest match: <b>{html.escape(str(best))}</b> '
                        f'({match[0] * 100:.0f}% similar).</div>', unsafe_allow_html=True)

st.markdown('<div class="footer">Built by Apurba Halder · ML Real Estate System</div>', unsafe_allow_html=True)