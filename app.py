"""Where should a finance graduate live? An alien relocation office.

Run on your laptop with:  streamlit run app.py
Data: data/county_table.csv, built by scripts/build_county_table.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DATA = Path(__file__).parent / "data" / "county_table.csv"

# One entry per factor: column, plain label, unit, direction.
# "lower" means a smaller value is better, "higher" means a larger one is.
FACTORS = {
    "rent": dict(col="rent_sep2026", label="Low rent", unit="$ per month",
                 better="lower", source="Zillow, September 2026"),
    "jobs": dict(col="job_growth_pct", label="Job growth", unit="% change in employed residents, 2018 to 2023",
                 better="higher", source="USDA Economic Research Service, 2023"),
    "edu": dict(col="some_college_pct", label="Educated neighbors", unit="% of adults 25 to 44 with some college",
                better="higher", source="County Health Rankings, 2025"),
    "family": dict(col="family_miles", label="Close to family", unit="miles to your family's county",
                   better="lower", source="Census county gazetteer, 2025"),
}

st.set_page_config(page_title="Xeno-Relocation Office", page_icon="🛸", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;800&family=Space+Mono:wght@400;700&display=swap');

.stApp {
  background-color: #05060F;
  background-image:
    radial-gradient(1px 1px at 12% 18%, #ffffffcc 50%, transparent 51%),
    radial-gradient(1px 1px at 78% 9%, #ffffff99 50%, transparent 51%),
    radial-gradient(1.5px 1.5px at 45% 62%, #b7ffb0aa 50%, transparent 51%),
    radial-gradient(1px 1px at 88% 74%, #ffffffaa 50%, transparent 51%),
    radial-gradient(1px 1px at 23% 83%, #ffffff88 50%, transparent 51%),
    radial-gradient(1.5px 1.5px at 63% 31%, #ffffffbb 50%, transparent 51%),
    radial-gradient(ellipse at 85% -10%, #1d3b2a55 0%, transparent 55%),
    radial-gradient(ellipse at 0% 110%, #2a1a4a66 0%, transparent 55%);
  background-attachment: fixed;
}
html, body, [class*="css"], .stMarkdown, p, label, li { font-family: 'Space Mono', monospace; }
h1, h2, h3 { font-family: 'Orbitron', sans-serif !important; letter-spacing: 0.06em; }
h1 { color: #7CFF6B; text-shadow: 0 0 18px #7CFF6B88; }
h2, h3 { color: #C9A8FF; }

.transmission {
  border: 1px solid #7CFF6B55; border-left: 4px solid #7CFF6B;
  background: #0F1633cc; padding: 0.9rem 1.1rem; border-radius: 6px;
  color: #CDEFD0; font-size: 0.95rem;
}
.transmission b { color: #7CFF6B; }
.tag {
  font-family: 'Orbitron', sans-serif; font-size: 0.75rem; letter-spacing: 0.3em;
  color: #C9A8FF; margin-bottom: -0.6rem;
}
.ufo { display: inline-block; animation: hover 3s ease-in-out infinite; }
@keyframes hover { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-8px); } }
.weightbar { height: 10px; border-radius: 5px; background: linear-gradient(90deg, #7CFF6B, #C9A8FF);
  box-shadow: 0 0 8px #7CFF6B88; }
.weightrow { display: grid; grid-template-columns: 11rem 1fr 4.5rem; gap: 0.6rem; align-items: center;
  margin: 0.25rem 0; font-size: 0.9rem; }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data
def load_counties():
    return pd.read_csv(DATA, dtype={"fips": str})


def miles_between(lat1, lon1, lat2, lon2):
    """Straight-line (great-circle) distance in miles between points given in degrees."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 3958.8 * 2 * np.arcsin(np.sqrt(a))


def percentile_score(values, better):
    """0 to 100 score where the best county scores 100.

    lower is better:  percent of counties with a value at or above this one
    higher is better: percent of counties with a value at or below this one
    """
    return values.rank(ascending=(better == "higher"), method="max", pct=True) * 100


counties = load_counties()

# ---------- header ----------
st.markdown('<div class="tag">XENO-RELOCATION OFFICE · EARTH DIVISION</div>', unsafe_allow_html=True)
st.title("Where should a finance graduate live?")
st.markdown(
    """
<div class="transmission"><span class="ufo">🛸</span>
<b>INCOMING TRANSMISSION.</b> Greetings, traveler. You have landed in the United States with a
finance degree and no idea where to park your saucer. Tune the signals below to tell our
scanners what matters to you, and we will rank every county on the planet that we have data for.
</div>
""",
    unsafe_allow_html=True,
)
st.write("")

left, right = st.columns([1, 1.6], gap="large")

# ---------- part 1: the form ----------
with left:
    st.subheader("1 · Tune your signals")
    st.caption("0 means you do not care at all. 10 means it matters most.")

    sliders = {}
    for key in ("rent", "jobs", "edu"):
        f = FACTORS[key]
        sliders[key] = st.slider(f"{f['label']}  ({f['unit']})", 0, 10, 5, key=f"w_{key}")

    has_family = st.toggle("My family lives on this planet", value=True)
    family_fips = None
    if has_family:
        c1, c2 = st.columns(2)
        states = sorted(counties["state"].unique())
        state = c1.selectbox("Family's state", states, index=states.index("AR"))
        in_state = counties[counties["state"] == state].sort_values("county")
        names = in_state["county"].tolist()
        default = names.index("Benton County") if "Benton County" in names else 0
        county_name = c2.selectbox("Family's county", names, index=default)
        family_fips = in_state.loc[in_state["county"] == county_name, "fips"].iloc[0]
        sliders["family"] = st.slider(
            f"{FACTORS['family']['label']}  ({FACTORS['family']['unit']})", 0, 10, 5, key="w_family"
        )
    else:
        sliders["family"] = 0

# ---------- compute weights and fit score ----------
data = counties.copy()
if family_fips is not None:
    home = data.loc[data["fips"] == family_fips].iloc[0]
    data["family_miles"] = miles_between(home["lat"], home["lon"], data["lat"], data["lon"])
else:
    data["family_miles"] = np.nan

active = {k: w for k, w in sliders.items() if w > 0}
total = sum(active.values())

with left:
    st.subheader("Weights received")
    st.caption("Each factor's share of the fit score is its slider value divided by the sum of all sliders.")
    if total == 0:
        st.warning("All signals are at 0. Turn at least one slider up so the scanners know what to look for.")
    else:
        rows = []
        for key, f in FACTORS.items():
            w = sliders.get(key, 0)
            share = w / total * 100
            rows.append(
                f'<div class="weightrow"><span>{f["label"]}</span>'
                f'<div class="weightbar" style="width:{max(share, 0.5):.1f}%; opacity:{1 if w else 0.25}"></div>'
                f"<span>{w} → {share:.0f}%</span></div>"
            )
        st.markdown("".join(rows), unsafe_allow_html=True)

# ---------- part 2: the ranking ----------
with right:
    st.subheader("2 · Scan results: your top 10 counties")
    if total > 0:
        cols = [FACTORS[k]["col"] for k in active]
        pool = data.dropna(subset=cols).copy()
        fit = 0
        for key, w in active.items():
            f = FACTORS[key]
            pool[f"score_{key}"] = percentile_score(pool[f["col"]], f["better"])
            fit = fit + w * pool[f"score_{key}"]
        pool["fit"] = fit / total
        pool = pool.sort_values("fit", ascending=False).reset_index(drop=True)
        pool.insert(0, "rank", pool.index + 1)

        left_out = len(data) - len(pool)
        st.markdown(
            f'<div class="transmission">Scanned <b>{len(pool):,}</b> of {len(data):,} counties. '
            f"{left_out:,} were left out because our sensors have no reading for at least one "
            f"factor you turned on (most often rent, which Zillow reports for only 1,358 counties).</div>",
            unsafe_allow_html=True,
        )
        st.write("")

        show = pool.head(10).copy()
        show["place"] = show["county"] + ", " + show["state"]
        table_cols = ["rank", "place", "fit", "rent_sep2026", "job_growth_pct", "some_college_pct"]
        if family_fips is not None:
            table_cols.append("family_miles")
        st.dataframe(
            show[table_cols],
            hide_index=True,
            width="stretch",
            column_config={
                "rank": st.column_config.NumberColumn("Rank", format="%d"),
                "place": st.column_config.TextColumn("County"),
                "fit": st.column_config.ProgressColumn(
                    "Fit score (0 to 100)", min_value=0, max_value=100, format="%.1f"
                ),
                "rent_sep2026": st.column_config.NumberColumn("Rent ($/month)", format="$%.0f"),
                "job_growth_pct": st.column_config.NumberColumn("Job growth (%)", format="%.1f%%"),
                "some_college_pct": st.column_config.NumberColumn("Some college (%)", format="%.1f%%"),
                "family_miles": st.column_config.NumberColumn("Miles to family", format="%.0f mi"),
            },
        )
        st.caption(
            "Fit score = weighted average of the county's percentile scores. On each factor the best "
            "county scores 100. Sources: Zillow rent, September 2026; USDA ERS employment, 2018 to 2023; "
            "County Health Rankings, 2025; Census county gazetteer, 2025."
        )
