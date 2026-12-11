"""Where should a finance alien live? An alien relocation office.

The visitor answers a short quiz (multiple choice, a ranking and importance ratings).
Each answer gives points to factors; a factor's weight is the number of points it collected.
The fit score is the weighted average of each county's percentile scores.

Run on your laptop with:  streamlit run app.py
Data: data/county_table.csv, built by scripts/build_county_table.py
"""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ui_fx import console_strip, podium, story_intro, ufo_meter

DATA = Path(__file__).parent / "data" / "county_table.csv"
GEO = Path(__file__).parent / "data" / "counties_geo.json"
RENT_HISTORY = Path(__file__).parent / "data" / "rent_history.csv"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
MONTH_LABELS = [m.capitalize() for m in MONTHS]
TEMP_COLS = [f"temp_{m}" for m in MONTHS]
DEFAULT_RANGE = (55, 80)

# One entry per factor: column, plain label, unit, direction, source.
# "lower" means a smaller value is better, "higher" means a larger one is.
FACTORS = {
    "rent": dict(col="rent_sep2026", label="Low rent", unit="$ per month",
                 better="lower", source="Zillow, September 2026"),
    "jobs": dict(col="job_growth_pct", label="Job growth", unit="% change in employed residents, 2018 to 2023",
                 better="higher", source="USDA Economic Research Service, 2023"),
    "edu": dict(col="some_college_pct", label="Education", unit="% of adults 25 to 44 with some college",
                better="higher", source="County Health Rankings, 2025"),
    "weather": dict(col="comfy_months", label="Comfortable weather", unit="months a year inside your comfortable range",
                    better="higher", source="NOAA nClimDiv county temperatures, 2015 to 2024"),
    "family": dict(col="family_miles", label="Close to family", unit="miles to your family's county",
                   better="lower", source="Census county gazetteer, 2025"),
}

# The quiz mixes three kinds of questions:
#   "choice": each answer gives 1 point to the factor named after it.
#   "rank":   the visitor puts the factors in order; last place gets 0 points, and each place
#             higher gets 1 more (with four factors: 3, 2, 1, 0).
#   "scale":  the visitor rates every factor: Not important 0, Somewhat 1, Very 2, Essential 3 points.
# Questions and answers about family are skipped when the visitor has no family to be near.
IMPORTANCE = ["Not important", "Somewhat important", "Very important", "Essential"]
QUESTIONS = [
    dict(kind="choice", zib="Zib's scanners need a starting point.",
         q="Which ONE of these matters most to you when choosing where to live?", answers=[
             ("Low rent", "rent"),
             ("Strong job growth in the area", "jobs"),
             ("A highly educated population (more adults with some college)", "edu"),
             ("Comfortable weather most of the year", "weather"),
             ("Living close to my family", "family"),
         ]),
    dict(kind="choice", zib="Zib has seen both on Earth TV and still can't decide.",
         q="You're choosing between two cities. Which would you pick?", answers=[
             ("City A: rent is cheap, but local job growth is slow", "rent"),
             ("City B: rent is higher, but local jobs are growing fast", "jobs"),
         ]),
    dict(kind="range", zib="On Krelloq-7, summer is 900 °F. Zib has no idea what humans like.",
         q="What range of temperatures feels comfortable to you?"),
    dict(kind="rank", zib="Zib's computer only understands neat lists.",
         q="Rank these factors from most important to least important."),
    dict(kind="choice", family=True, zib="Zib's mother lives 40 light-years away. He gets it.",
         q="Would you live farther from your family to pay less rent?", answers=[
             ("Yes, lower rent is worth the extra distance", "rent"),
             ("No, I'd pay more to stay close to family", "family"),
         ]),
    dict(kind="choice", zib="Zib wants coworkers who can talk spreadsheets.",
         q="Which county sounds better for your career?", answers=[
             ("Most adults there have some college education, but job growth is slow", "edu"),
             ("Fewer adults have college education, but jobs are growing fast", "jobs"),
         ]),
    dict(kind="choice", zib="Zib's saucer has no air conditioning.",
         q="Which trade-off would you rather make?", answers=[
             ("Mild weather most of the year, but higher rent", "weather"),
             ("Harsh summers or winters, but lower rent", "rent"),
         ]),
    dict(kind="scale", zib="Fine-tune Zib's scanners: one dial per factor.",
         q="How important is each factor to you?"),
    dict(kind="choice", family=True, zib="Zib moved 40 light-years for a job. He has opinions.",
         q="A great job offer comes up 1,000 miles from your family. Would you take it?", answers=[
             ("Yes, career growth comes first", "jobs"),
             ("No, I'd look for a job closer to home", "family"),
         ]),
    dict(kind="choice", zib="Zib can only pick one upgrade for his new home.",
         q="Which would you rather have where you live?", answers=[
             ("A county where most adults have some college education", "edu"),
             ("A county with comfortable temperatures most of the year", "weather"),
         ]),
    dict(kind="choice", zib="Last question before Zib fires up the engines.",
         q="Which of these would bother you the most?", answers=[
             ("Spending a big share of my paycheck on rent", "rent"),
             ("Living where good jobs are hard to find", "jobs"),
             ("Being far away from my family", "family"),
             ("Living where few adults went to college", "edu"),
             ("Months of weather that is too hot or too cold", "weather"),
         ]),
]

PERSONAS = {
    "rent": ("THE THRIFTY SAUCER", "You came to Earth to stack credits, not to hand them to landlords."),
    "jobs": ("THE HYPERDRIVE HUSTLER", "You follow the hiring beacons wherever they blink."),
    "edu": ("THE BRAIN COLLECTOR", "You want to live where people kept learning after high school."),
    "weather": ("THE CLIMATE CONNOISSEUR", "Krelloq-7 hits 900 °F in summer. You'd like something nicer."),
    "family": ("THE HOMING BEACON", "No galaxy is worth missing the family feast."),
}

st.set_page_config(page_title="Xeno-Relocation Office", page_icon="🛸", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');

.stApp {
  background-color: #05060F;
  background-image:
    radial-gradient(2px 2px at 12% 18%, #ffffffcc 50%, transparent 51%),
    radial-gradient(2px 2px at 78% 9%, #ffffff99 50%, transparent 51%),
    radial-gradient(3px 3px at 45% 62%, #b7ffb0aa 50%, transparent 51%),
    radial-gradient(2px 2px at 88% 74%, #ffffffaa 50%, transparent 51%),
    radial-gradient(2px 2px at 23% 83%, #ffffff88 50%, transparent 51%),
    radial-gradient(3px 3px at 63% 31%, #C9A8FFbb 50%, transparent 51%),
    repeating-linear-gradient(0deg, #ffffff05 0 1px, transparent 1px 3px);
  background-attachment: fixed;
}
html, body, [class*="css"], .stMarkdown, p, label, li, input, textarea, [data-baseweb] {
  font-family: 'VT323', monospace; }
.stMarkdown p, .stMarkdown li, label p { font-size: 1.3rem; line-height: 1.3; }
[data-testid="stCaptionContainer"] p { font-size: 1.15rem; }
h1, h2, h3 { font-family: 'Press Start 2P', monospace !important; letter-spacing: 0.02em; line-height: 1.5 !important; }
h1 { color: #7CFF6B; text-shadow: 3px 3px 0 #2A1A4A, 0 0 16px #7CFF6B88; font-size: 1.7rem !important; }
h2 { color: #C9A8FF; font-size: 1.15rem !important; }
h3 { color: #C9A8FF; font-size: 0.95rem !important; }

.transmission {
  border: 4px solid #7CFF6B; background: #0F1633; padding: 0.8rem 1.1rem;
  color: #CDEFD0; font-size: 1.3rem; box-shadow: 6px 6px 0 #7CFF6B33;
}
.transmission b { color: #7CFF6B; }
.verdict { border: 4px solid #FFD166; background: #0F1633; padding: 1rem 1.2rem; font-size: 1.45rem; color: #E4F5E6;
  animation: beamin 0.6s steps(6), glow 2.4s ease-in-out infinite; }
.verdict b { color: #FFD166; }
.verdict .facts { margin-top: 0.4rem; font-size: 1.2rem; color: #8C93B8; }
@keyframes glow { 0%, 100% { box-shadow: 6px 6px 0 #FFD16633, 0 0 8px #FFD16633; }
  50% { box-shadow: 6px 6px 0 #FFD16655, 0 0 26px #FFD16688; } }
.tag { font-family: 'Press Start 2P', monospace; font-size: 0.6rem; letter-spacing: 0.15em; color: #C9A8FF; margin-bottom: -0.4rem; }

/* quiz */
.probe-count { font-family: 'Press Start 2P', monospace; font-size: 0.6rem; letter-spacing: 0.1em; color: #C9A8FF; }
.question {
  font-family: 'Press Start 2P', monospace; font-size: 1rem; line-height: 1.9; color: #E4F5E6;
  margin: 0.6rem 0 1.2rem 0; animation: beamin 0.5s steps(6);
}
@keyframes beamin { from { opacity: 0; transform: translateX(-24px); } to { opacity: 1; transform: translateX(0); } }
div.stButton > button {
  min-height: 3.2rem; background: #0F1633; color: #E4F5E6; border: 3px solid #7CFF6B; border-radius: 0;
  box-shadow: 5px 5px 0 #7CFF6B44; transition: transform 0.08s steps(2), box-shadow 0.08s steps(2);
}
div.stButton > button p { font-family: 'VT323', monospace; font-size: 1.35rem; }
div.stButton > button:hover { background: #7CFF6B; color: #05060F; border-color: #7CFF6B;
  transform: translate(-2px, -2px); box-shadow: 7px 7px 0 #C9A8FF88; }
div.stButton > button:active { transform: translate(3px, 3px); box-shadow: 1px 1px 0 #7CFF6B44; }
div.stButton > button:disabled { border-color: #2C3A6B; color: #6B739C; box-shadow: none; }
[data-baseweb="select"] > div { border-radius: 0 !important; border: 3px solid #C9A8FF !important; }
.stTabs [data-baseweb="tab"] p { font-family: 'Press Start 2P', monospace; font-size: 0.6rem; }
[data-testid="stMetricValue"] { font-family: 'Press Start 2P', monospace; color: #7CFF6B; }
[data-testid="stExpander"] details { border: 3px solid #C9A8FF; border-radius: 0; }
iframe { border: none; }
/* the ranking question must be clicked in order, so hide the menu's built-in 'Select all' */
[data-key="__select_all__"] { display: none !important; }

/* the spaceship viewport around the map */
.st-key-viewport {
  background: radial-gradient(ellipse at center, #0F1633 0%, #05060F 75%);
  border: 10px solid #6B739C; outline: 4px solid #B7BEDF; outline-offset: -14px;
  box-shadow: inset 0 0 40px #000, 0 0 0 4px #05060F, 0 0 30px #7CFF6B33; padding: 18px 18px 6px 18px;
  border-radius: 28px;
}
.viewport-label { font-family: 'Press Start 2P', monospace; font-size: 0.6rem; color: #FFB86B;
  display: flex; justify-content: space-between; }
.viewport-label .blink { animation: blink 1s steps(1) infinite; color: #FF6BD6; }
@keyframes blink { 50% { opacity: 0; } }
.lock { font-family: 'Press Start 2P', monospace; font-size: 0.75rem; color: #7CFF6B; text-align: center;
  padding: 0.6rem; border: 3px dashed #7CFF6B; margin: 0.4rem 0; }

/* results */
.persona { text-align: center; padding: 1.4rem; border: 4px solid #C9A8FF; background: #0F1633;
  box-shadow: 8px 8px 0 #C9A8FF33; animation: beamin 0.6s steps(6); }
.persona .name { font-family: 'Press Start 2P', monospace; font-size: 1.5rem; color: #7CFF6B;
  text-shadow: 3px 3px 0 #2A1A4A, 0 0 14px #7CFF6B99; margin: 0.5rem 0; }
.persona .line { color: #CDEFD0; font-size: 1.35rem; }
.weightbar { height: 12px; background: repeating-linear-gradient(90deg, #7CFF6B 0 8px, #3E9E36 8px 10px); }
.weightrow { margin: 0.55rem 0; font-size: 1.25rem; }
.weightrow .top { display: flex; justify-content: space-between; margin-bottom: 0.2rem; }
.weighttrack { background: #0F1633; border: 2px solid #2C3A6B; width: 100%; }
.weightparts { font-size: 1.05rem; color: #8C93B8; margin-top: 0.1rem; }
</style>
""",
    unsafe_allow_html=True,
)


# Each loader takes the file's last-changed time, so a rebuilt data file is read again
# instead of an old copy kept in Streamlit's cache.
@st.cache_data
def load_counties(changed=None):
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


def quiz_questions():
    """The questions this visitor sees, which depends on whether they have family on Earth."""
    if st.session_state.family_fips is None:
        return [q for q in QUESTIONS if not q.get("family")]
    return QUESTIONS


def restart(story=False):
    st.session_state.step = -1 if story else 0
    st.session_state.family_fips = None
    st.session_state.answers = []
    st.session_state.scanned = False
    st.session_state.map_state = None
    st.session_state.map_county = None
    st.session_state.map_ver = st.session_state.get("map_ver", 0) + 1


@st.cache_data
def load_geo(changed=None):
    with open(GEO, encoding="utf-8") as f:
        return json.load(f)


@st.cache_data
def load_rent_history(changed=None):
    return pd.read_csv(RENT_HISTORY, dtype={"fips": str})


def tally(answers, keys):
    """Points per factor from the answers, kept apart by question type so the page can show them."""
    parts = {k: {"choice": 0, "rank": 0, "scale": 0} for k in keys}
    for a in answers:
        if a["kind"] == "choice":
            parts[a["factor"]]["choice"] += 1
        elif a["kind"] == "rank":
            n = len(a["order"])
            for i, k in enumerate(a["order"]):
                parts[k]["rank"] += n - 1 - i
        elif a["kind"] == "scale":
            for k, v in a["values"].items():
                parts[k]["scale"] += v
    return parts


def comfy_months(data, lo, hi):
    """Number of months (0 to 12) whose 2015-2024 average temperature is inside lo..hi deg F (ends included).
    Counties without NOAA temperatures get a blank, not 0."""
    temps = data[TEMP_COLS]
    return ((temps >= lo) & (temps <= hi)).sum(axis=1).where(temps.notna().all(axis=1))


def chosen_range(answers):
    """The comfortable temperature range from the quiz, or the default if not answered."""
    for a in reversed(answers):
        if a["kind"] == "range":
            return a["lo"], a["hi"]
    return DEFAULT_RANGE


MAP_COLORS = [[0, "#14361d"], [1, "#7CFF6B"]]


def style_map(fig, height):
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      dragmode=False, font=dict(family="VT323, monospace", size=18),
                      hoverlabel=dict(bgcolor="#05060F", bordercolor="#7CFF6B", font_color="#7CFF6B"))
    return fig


def state_map():
    """All states, glowing on the viewport. Clicking one picks it."""
    states = sorted(s for s in load_counties(DATA.stat().st_mtime)["state"].unique() if s != "PR")
    fig = go.Figure(go.Choropleth(
        locations=states, z=[1] * len(states), locationmode="USA-states", colorscale=MAP_COLORS,
        zmin=0, zmax=2, showscale=False, marker_line_color="#7CFF6B", marker_line_width=1.5,
        hovertemplate="%{location}<extra>CLICK TO SCAN</extra>",
    ))
    fig.update_geos(scope="usa", bgcolor="rgba(0,0,0,0)", showlakes=False, showland=True, landcolor="#0F1633")
    return style_map(fig, 440)


def county_map(state, selected):
    """One state's counties, zoomed in. The selected county glows bright green."""
    feats = [f for f in load_geo(GEO.stat().st_mtime)["features"] if f["properties"]["state"] == state]
    ids = [f["id"] for f in feats]
    fig = go.Figure(go.Choropleth(
        geojson={"type": "FeatureCollection", "features": feats}, locations=ids, featureidkey="id",
        z=[2 if i == selected else 1 for i in ids], zmin=0, zmax=2, colorscale=MAP_COLORS, showscale=False,
        text=[f["properties"]["name"] for f in feats], marker_line_color="#7CFF6B", marker_line_width=0.8,
        hovertemplate="%{text}<extra>CLICK TO LOCK ON</extra>",
    ))
    fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
    return style_map(fig, 440)


def clicked_location(event):
    """The state or county code the visitor clicked on a map, if any."""
    try:
        points = event["selection"]["points"]
    except (KeyError, TypeError):
        return None
    if not points:
        return None
    p = points[0]
    return p.get("location") or p.get("id")


MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}
# Census Bureau regions, by state postal code
REGIONS = {
    "Northeast": ["CT", "ME", "MA", "NH", "RI", "VT", "NJ", "NY", "PA"],
    "Midwest": ["IL", "IN", "MI", "OH", "WI", "IA", "KS", "MN", "MO", "NE", "ND", "SD"],
    "South": ["DE", "DC", "FL", "GA", "MD", "NC", "SC", "VA", "WV", "AL", "KY", "MS", "TN", "AR", "LA", "OK", "TX"],
    "West": ["AZ", "CO", "ID", "MT", "NV", "NM", "UT", "WY", "AK", "CA", "HI", "OR", "WA"],
    "Puerto Rico": ["PR"],
}
FACTOR_COLORS = {"rent": "#7CFF6B", "jobs": "#C9A8FF", "edu": "#4FD1FF", "weather": "#FFD166", "family": "#FFB86B"}


def fmt(key, v):
    """A factor value written out with its unit."""
    if pd.isna(v):
        return "no reading"
    return {"rent": f"${v:,.0f} per month", "jobs": f"{v:+.1f}%", "edu": f"{v:.1f}%",
            "weather": f"{v:.0f} of 12 months", "family": f"{v:,.0f} miles"}[key]


def style_fig(fig, height):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,22,51,0.55)",
        font=dict(family="VT323, monospace", color="#E4F5E6", size=16), height=height,
        margin=dict(l=10, r=10, t=60, b=10), title_font=dict(family="Press Start 2P, monospace", size=12, color="#C9A8FF"),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, title_text=""),
    )
    return fig


def score_pool(data, active):
    """Keep counties with a value on every weighted factor, score them, and rank by fit score."""
    total = sum(active.values())
    pool = data.dropna(subset=[FACTORS[k]["col"] for k in active]).copy()
    fit = 0
    for key, w in active.items():
        f = FACTORS[key]
        pool[f"score_{key}"] = percentile_score(pool[f["col"]], f["better"])
        fit = fit + w * pool[f"score_{key}"]
    pool["fit"] = fit / total
    pool = pool.sort_values("fit", ascending=False).reset_index(drop=True)
    pool.insert(0, "rank", pool.index + 1)
    pool["place"] = pool["county"] + ", " + pool["state"]
    return pool


def how_it_works(counties):
    """The methodology page. Every number on it is computed from the data when the page loads."""
    n = len(counties)
    have = {k: int(counties[FACTORS[k]["col"]].notna().sum()) for k in ("rent", "jobs", "edu")}
    have["weather"] = int(counties[TEMP_COLS].notna().all(axis=1).sum())
    all3 = int(counties[[FACTORS[k]["col"] for k in ("rent", "jobs", "edu")]].notna().all(axis=1).sum())
    all4 = int(counties[[FACTORS[k]["col"] for k in ("rent", "jobs", "edu")] + TEMP_COLS].notna().all(axis=1).sum())
    pr = counties[counties["state"] == "PR"]
    extreme = counties[counties["job_growth_pct"].abs() > 50]
    top_job = counties.loc[counties["job_growth_pct"].idxmax()]
    choice_qs = [q for q in QUESTIONS if q["kind"] == "choice"]
    offered = {k: sum(any(f == k for _, f in q["answers"]) for q in choice_qs) for k in FACTORS}
    no_family = [q for q in QUESTIONS if not q.get("family")]
    rh = load_rent_history(RENT_HISTORY.stat().st_mtime)
    ct = counties[counties["state"] == "CT"]
    wx_missing = counties[counties[TEMP_COLS].isna().any(axis=1)]["state"].value_counts()
    benton = counties[counties["fips"] == "05007"].iloc[0]
    benton_months = int(comfy_months(benton.to_frame().T, *DEFAULT_RANGE).iloc[0])

    st.subheader("How this works")
    st.markdown(
        f"""
**The data.** The site starts from the Census Bureau's 2025 county gazetteer, which lists
**{n:,}** counties and county equivalents, including {len(pr)} Puerto Rico municipios. Each
factor below was downloaded from its source and joined to that list by the 5-digit county code
(the FIPS code, kept as text so codes such as 05007 keep their leading zero).
"""
    )
    table = pd.DataFrame([
        ["Low rent", "Typical monthly rent for a home (Zillow Observed Rent Index)", "lower",
         "Zillow, September 2026", f"{have['rent']:,}"],
        ["Job growth", "Change in the number of employed residents from 2018 to 2023, in percent", "higher",
         "USDA Economic Research Service, county unemployment data (2023 release)", f"{have['jobs']:,}"],
        ["Education", "Share of adults aged 25 to 44 with some education after high school, in percent",
         "higher", "County Health Rankings & Roadmaps, 2025 release", f"{have['edu']:,}"],
        ["Comfortable weather", "Number of months (0 to 12) whose average temperature over 2015 to 2024 falls "
         "inside the comfortable range you choose in the quiz", "more months",
         "NOAA nClimDiv county average temperature, 2015 to 2024 (file version dated December 7, 2026)",
         f"{have['weather']:,}"],
        ["Close to family", "Straight-line distance from each county's center point to the center of your "
         "family's county, in miles", "closer", "Census Bureau county gazetteer, 2025", f"{n:,}"],
    ], columns=["Factor", "What it measures", "Better when", "Source and date", "Counties with a value"])
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption("One row per factor: what it measures, which direction counts as better, where and when the "
               "data came from, and how many of the counties have a value for it.")
    st.markdown(
        f"""
**How the weather factor is built.** The county table holds each county's average temperature for
each calendar month, averaged over the ten years 2015 to 2024 (NOAA's nClimDiv county file). NOAA
numbers the states in its own alphabetical order (Arkansas is 03, but 05 in Census codes), so each NOAA
state code was translated to the Census code before joining; {have['weather']:,} of {n:,} counties got
values. When you pick a comfortable range in the quiz, the site counts, for every county, how many of
its 12 months fall inside that range, ends included. For example, with the default range of
{DEFAULT_RANGE[0]} to {DEFAULT_RANGE[1]} °F, Benton County, Arkansas (January {benton['temp_jan']:.1f} °F,
July {benton['temp_jul']:.1f} °F) has **{benton_months}** comfortable months.

**Extra data on the comparison and map tabs** (shown for comparison only; it does not change the fit score):
- **Rent over time:** Zillow's typical monthly rent for every month from January 2015 to September 2026,
  for the {len(rh):,} counties Zillow covers.
- **Map outlines:** Census Bureau 2025 cartographic boundary file for counties (1:20,000,000 scale).
"""
    )

    st.markdown(
        f"""
**How your answers become weights.** The quiz has {len(QUESTIONS)} questions ({len(no_family)} if you
have no family to be near, because the family questions and family answers are skipped). There are
three kinds that give points to factors, plus one question that sets your comfortable temperature range
(it gives no points; it decides how the weather factor is measured):
- **Multiple choice** ({len(choice_qs)} questions): your answer gives **1 point** to the factor it names.
- **Ranking** (1 question): you put the factors in order. Last place gets 0 points and each place higher
  gets 1 more, so with five factors the order is worth **4, 3, 2, 1 and 0** points (with four: 3, 2, 1, 0).
- **Importance ratings** (1 question): you rate each factor. *Not important* = 0, *Somewhat important*
  = 1, *Very important* = 2 and *Essential* = 3 points.

A factor's **weight is the total of its points** from all three kinds, and its share of the fit score is
its points divided by all your points. A factor with 0 points is left out of the ranking. The results
screen shows every factor's points, split into choices, ranking and importance, and its share.

**How the ranking tab filters and ranks states.** The region and state menus only narrow the list you
see; they never change any county's fit score or national rank. Regions are the Census Bureau's four
regions (Northeast, Midwest, South, West), plus Puerto Rico. A **state's rank** is set by its single best
county's fit score, because a visitor only needs one place to live; the chart and table also show the
average fit across the state's ranked counties.

**How the fit score is computed.**
1. Keep only the counties that have a value on every factor with a weight above 0.
2. Give each kept county a **percentile score** from 0 to 100 on each factor. When lower is better
   (rent, distance), the score is the percent of kept counties whose value is at or above the
   county's own. When higher is better (job growth, education, comfortable months), it is the percent
   at or below. The best county on a factor scores 100, and tied counties share the same score (many
   counties have the same number of comfortable months).
3. The **fit score** is the weighted average of those percentile scores:
   (weight₁ × score₁ + weight₂ × score₂ + …) ÷ (weight₁ + weight₂ + …).
"""
    )

    # worked example, computed live
    ex = score_pool(counties.assign(family_miles=np.nan), {"rent": 3, "jobs": 2, "edu": 1})
    b = ex[ex["fips"] == "05007"].iloc[0]
    st.markdown(
        f"""
**Worked example.** Give rent a weight of 3, job growth 2 and education 1. Among the {len(ex):,} counties
with all three values, Benton County, Arkansas has a rent of {fmt('rent', b['rent_sep2026'])}
(score {b['score_rent']:.1f}), job growth of {fmt('jobs', b['job_growth_pct'])} (score {b['score_jobs']:.1f})
and {fmt('edu', b['some_college_pct'])} of young adults with some college (score {b['score_edu']:.1f}).
Its fit score is (3 × {b['score_rent']:.1f} + 2 × {b['score_jobs']:.1f} + 1 × {b['score_edu']:.1f}) ÷ 6
= **{b['fit']:.1f}**, which ranks #{b['rank']} of {len(ex):,}.
"""
    )

    st.markdown(
        f"""
**Caveats.**
- **Rent covers only {have['rent']:,} of {n:,} counties.** Zillow publishes a typical rent only where it
  has enough rental listings, mostly larger markets. Any ranking that uses rent leaves out every other
  county, which is why many rural counties never appear. {all3:,} counties have rent, job growth and
  education all filled in, and {all4:,} also have weather, so a visitor who weights all five factors is
  ranked on {all4:,} counties.
- **Counties with a blank are left out**, not given a score of zero. Education is blank for
  {n - have['edu']:,} counties and job growth for {n - have['jobs']:,}. The {len(pr)} Puerto Rico
  municipios have no rent or education values, so they appear only when neither factor is weighted.
- **Small counties can have extreme job growth.** {len(extreme)} counties changed by more than 50% in
  either direction; {top_job['county']}, {top_job['state']} grew {top_job['job_growth_pct']:.0f}%. In a
  county with very few workers, a handful of new jobs is a huge percent change. Percentile scores stop
  one extreme value from swamping the others, but such counties can still rank high.
- **Scores are relative.** A percentile score compares a county only with the other counties kept in
  your ranking, so the same county can score differently for different visitors.
- **The data years differ:** rent is from September 2026, job growth covers 2018 to 2023, weather
  averages 2015 to 2024, and the 2025 education figures come from survey data collected in earlier years.
- **Monthly averages hide daily swings.** A month that averages 70 °F can still have very hot afternoons
  and cold nights, and humidity is not measured.
- **Distance is a straight line** between county center points, not driving distance or time.
- **The multiple-choice questions are not perfectly balanced.** Rent appears as an answer in
  {offered['rent']} of them, job growth in {offered['jobs']}, education in {offered['edu']}, weather in
  {offered['weather']} and family in {offered['family']}, so a visitor who answers at random leans slightly
  toward rent and job growth. The ranking and importance questions treat every factor the same way.
- **Weather is missing for {n - have['weather']:,} counties:** {", ".join(f"{st_} ({c})" for st_, c in wx_missing.items())}.
  NOAA does not cover Puerto Rico and still reports Connecticut by its 8 old counties, which do not match
  the 9 planning regions in the 2025 codes.
- **Connecticut** uses its 9 planning regions as county equivalents in the 2025 codes. Zillow and USDA
  still report Connecticut by its 8 old counties, which do not line up with the new regions, so its rent
  values ({ct['rent_sep2026'].notna().sum()} of 9) and job growth values ({ct['job_growth_pct'].notna().sum()} of 9)
  are blank and Connecticut is left out of any ranking that uses rent or job growth. Education covers
  {ct['some_college_pct'].notna().sum()} of 9.
"""
    )


counties = load_counties(DATA.stat().st_mtime)
if "step" not in st.session_state:
    restart(story=True)

# ---------- header ----------
st.markdown('<div class="tag">XENO-RELOCATION OFFICE · EARTH DIVISION</div>', unsafe_allow_html=True)
st.title("Where should a finance alien live?")

questions = quiz_questions() if st.session_state.step > 0 else QUESTIONS
total_steps = len(questions) + 1  # family question plus the trade-off questions
step = st.session_state.step

# ---------- step -1: the story ----------
if step == -1:
    st.iframe(story_intro(440), height=440)
    if st.button("🚀  BEGIN MISSION: HELP ZIB FIND HIS NEW HOME", key="begin", width="stretch"):
        st.session_state.step = 0
        st.rerun()
    st.caption("Use NEXT inside the screen to read Zib's story, or skip straight to the mission.")
    st.write("")
    with st.expander("📖  How this works: the data, the weights, the fit score and the caveats"):
        how_it_works(counties)

# ---------- step 0: where is the family, picked on the viewport map ----------
elif step == 0:
    st.iframe(ufo_meter(0, len(QUESTIONS), "idle"), height=300)
    ms, mc, ver = st.session_state.map_state, st.session_state.map_county, st.session_state.map_ver
    if mc:
        row = counties.loc[counties["fips"] == mc].iloc[0]
        msg = f"{row['county']}, {row['state']}! Home signal acquired. Press LOCK ON below to continue."
    elif ms:
        msg = f"Ah, {ms}! Zooming my scanners in... Now click your family's county."
    else:
        msg = ("Greetings, human! Before I pick a landing zone: where does YOUR Earth family live? "
               "Click a state on my viewport. I hear Earthlings visit family for something called Thanksgiving.")
    st.markdown('<div class="question">First, the home signal. Where does your Earth family live?</div>',
                unsafe_allow_html=True)

    with st.container(key="viewport"):
        st.markdown(
            '<div class="viewport-label"><span>◉ VIEWPORT 01 · TARGET: EARTH / NORTH AMERICA</span>'
            f'<span class="blink">● {"SCANNING " + ms if ms else "LIVE"}</span></div>',
            unsafe_allow_html=True,
        )
        if ms is None:
            event = st.plotly_chart(state_map(), on_select="rerun", selection_mode="points",
                                    key=f"smap{ver}", config={"displayModeBar": False}, width="stretch")
            loc = clicked_location(event)
            if loc:
                st.session_state.map_state = loc
                st.rerun()
        else:
            event = st.plotly_chart(county_map(ms, mc), on_select="rerun", selection_mode="points",
                                    key=f"cmap{ver}{ms}", config={"displayModeBar": False}, width="stretch")
            loc = clicked_location(event)
            if loc and loc != mc:
                st.session_state.map_county = loc
                st.rerun()
        st.iframe(console_strip(msg, sound="lock" if mc else ("scan" if ms else None)), height=150)

    if mc:
        st.markdown(f'<div class="lock">◎ TARGET: {row["county"].upper()}, {row["state"]}</div>',
                    unsafe_allow_html=True)
    b1, b2, b3 = st.columns(3)
    if b1.button("📡  Lock on to this home signal", disabled=mc is None, width="stretch"):
        st.session_state.family_fips = mc
        st.session_state.step = 1
        st.rerun()
    if b2.button("↩  Pick a different state", disabled=ms is None, width="stretch"):
        st.session_state.map_state = None
        st.session_state.map_county = None
        st.session_state.map_ver += 1
        st.rerun()
    if b3.button("🌌  I have no family on this planet", width="stretch"):
        st.session_state.family_fips = None
        st.session_state.step = 1
        st.rerun()

    with st.expander("📋  Prefer a list? Pick the state and county from menus (also covers Puerto Rico)"):
        c1, c2 = st.columns(2)
        states = sorted(counties["state"].unique())
        state = c1.selectbox("Family's state", states, index=None, placeholder="Pick a state")
        in_state = counties[counties["state"] == state].sort_values("county") if state else counties.iloc[0:0]
        county_name = c2.selectbox("Family's county", in_state["county"].tolist(), index=None,
                                   placeholder="Pick a county", disabled=state is None)
        if st.button("Show it on the viewport", disabled=county_name is None):
            st.session_state.map_state = state
            st.session_state.map_county = in_state.loc[in_state["county"] == county_name, "fips"].iloc[0]
            st.session_state.map_ver += 1
            st.rerun()
    with st.expander("📖  How this works: the data, the weights, the fit score and the caveats"):
        how_it_works(counties)

# ---------- steps 1..n: the questions ----------
elif step <= len(questions):
    item = questions[step - 1]
    keys_now = ["rent", "jobs", "edu", "weather"] + (["family"] if st.session_state.family_fips else [])
    st.iframe(ufo_meter(step, len(questions), "dodge"), height=300)
    st.markdown(f'<div class="probe-count">👽 ZIB ASKS · QUESTION {step} OF {len(questions)}</div>',
                unsafe_allow_html=True)
    st.markdown(f'<div class="question" id="q{step}">{item["q"]}</div>', unsafe_allow_html=True)
    st.caption(item["zib"])

    def answer(entry):
        st.session_state.answers.append(entry)
        st.session_state.step += 1
        st.rerun()

    if item["kind"] == "choice":
        choices = [(t, f) for t, f in item["answers"] if f in keys_now]
        for i, (text, factor) in enumerate(choices):
            if st.button(text, key=f"s{step}a{i}", width="stretch"):
                answer(dict(kind="choice", factor=factor))

    elif item["kind"] == "range":
        lo, hi = st.slider("Comfortable monthly average temperature (°F)", 20, 100, DEFAULT_RANGE,
                           key=f"range{step}")
        months = comfy_months(counties, lo, hi)
        st.caption(f"A month counts as comfortable when its average temperature over 2015 to 2024 is between "
                   f"{lo} and {hi} °F. With this range the typical county has {months.median():.0f} comfortable "
                   f"months a year, and {int((months == 12).sum()):,} counties have all 12.")
        if st.button("✅  Confirm my range", key=f"range_ok{step}", width="stretch"):
            answer(dict(kind="range", lo=lo, hi=hi))

    elif item["kind"] == "rank":
        n = len(keys_now)
        order = st.multiselect(
            "Click the factors in order: your most important factor first, your least important last.",
            keys_now, format_func=lambda k: FACTORS[k]["label"], key=f"rank{step}",
            placeholder="Click your #1 factor...",
        )
        if order:
            st.markdown("  \n".join(
                f"**#{i + 1}** {FACTORS[k]['label']} → {n - 1 - i} point{'s' if n - 1 - i != 1 else ''}"
                for i, k in enumerate(order)))
        if st.button("✅  Confirm my ranking", key=f"rank_ok{step}", disabled=len(order) != n, width="stretch"):
            answer(dict(kind="rank", order=list(order)))
        if len(order) != n:
            st.caption(f"Pick all {n} factors to continue ({len(order)} of {n} so far).")

    else:  # scale
        values = {}
        cols = st.columns(3) + st.columns(3)
        for col, k in zip(cols, keys_now):
            with col:
                level = st.select_slider(FACTORS[k]["label"], IMPORTANCE, value="Somewhat important",
                                         key=f"scale{step}{k}")
                values[k] = IMPORTANCE.index(level)
                st.caption(f"→ {values[k]} point{'s' if values[k] != 1 else ''}")
        if st.button("✅  Confirm these ratings", key=f"scale_ok{step}", width="stretch"):
            answer(dict(kind="scale", values=values))

    st.write("")
    if st.button("⬅  Back", key=f"back{step}"):
        if st.session_state.answers and step > 1:
            st.session_state.answers.pop()
        st.session_state.step -= 1
        st.rerun()

# ---------- results ----------
else:
    if not st.session_state.scanned:
        # Light speed on its own run: the jump, blank space over the old question, then the results.
        st.iframe(ufo_meter(len(questions), len(questions), "warp"), height=300)
        for _ in range(12):
            st.empty()
        time.sleep(3.0)
        st.session_state.scanned = True
        st.rerun()

    family_fips = st.session_state.family_fips
    keys = ["rent", "jobs", "edu", "weather"] + (["family"] if family_fips else [])
    lo, hi = chosen_range(st.session_state.answers)
    parts = tally(st.session_state.answers, keys)
    points = {k: sum(parts[k].values()) for k in keys}
    active = {k: p for k, p in points.items() if p > 0}
    total = sum(active.values())
    if total == 0:
        st.warning("Every factor ended up with 0 points, so there is nothing to rank. Retake the quiz "
                   "and give at least one factor some importance.")
        if st.button("🔄  Retake the quiz"):
            restart()
            st.rerun()
        st.stop()

    top = max(points, key=points.get)
    name, line = PERSONAS[top]
    st.markdown(
        f'<div class="persona"><div class="probe-count">YOUR EARTH PROFILE</div>'
        f'<div class="name">{name}</div><div class="line">{line}</div></div>',
        unsafe_allow_html=True,
    )
    st.write("")

    data = counties.copy()
    home = None
    if family_fips:
        home = data.loc[data["fips"] == family_fips].iloc[0]
        data["family_miles"] = miles_between(home["lat"], home["lon"], data["lat"], data["lon"])
    else:
        data["family_miles"] = np.nan
    data["comfy_months"] = comfy_months(data, lo, hi)
    pool = score_pool(data, active)

    tab_rank, tab_cmp, tab_map, tab_how = st.tabs(
        ["🏆  Ranking", "⚖️  Compare two counties", "🗺️  Map", "📖  How this works"]
    )

    # ----- ranking -----
    with tab_rank:
        best = pool.iloc[0]
        order = sorted(active, key=lambda k: best[f"score_{k}"], reverse=True)
        strong = order[0]
        beat_line = ""
        if len(pool) > 1:
            second = pool.iloc[1]
            beat_line = (f" It edges out #2, {second['place']}, by {best['fit'] - second['fit']:.1f} "
                         f"point{'s' if round(best['fit'] - second['fit'], 1) != 1 else ''}.")
        facts = " · ".join(fmt(k, best[FACTORS[k]["col"]]) + " " + {"rent": "rent", "jobs": "job growth",
                           "edu": "with some college", "weather": f"at {lo} to {hi} °F",
                           "family": "from family"}[k] for k in keys)
        st.markdown(
            f'<div class="verdict"><div class="probe-count">🏆 ZIB\'S VERDICT</div>'
            f'Your best fit is <b>{best["place"]}</b>, with a fit score of <b>{best["fit"]:.1f}</b> out of 100: '
            f'#1 of {len(pool):,} counties.{beat_line} Its strongest point for you is '
            f'<b>{FACTORS[strong]["label"].lower()}</b>, where it beats {best[f"score_{strong}"]:.0f}% of the '
            f'ranked counties.<div class="facts">{facts}</div></div>',
            unsafe_allow_html=True,
        )
        st.write("")
        top3_list = [dict(place=r["place"], fit=round(float(r["fit"]), 1)) for _, r in pool.head(3).iterrows()]
        st.iframe(podium(top3_list, 400), height=400)
        st.caption("The podium shows your three best-fit counties with their fit scores: gold for #1, silver "
                   "for #2 and bronze for #3. Zib has beamed down next to first place, the county where he "
                   "would land with the answers you gave.")

        left, right = st.columns([1, 1.9], gap="large")
        with left:
            st.subheader("Your weights")
            st.caption("A factor's weight is the total points your answers gave it: multiple choice + "
                       "ranking + importance ratings. Its share of the fit score is its points divided "
                       "by all points.")
            rows = []
            for key in keys:
                f = FACTORS[key]
                p = points[key]
                share = p / total * 100
                pc = parts[key]
                rows.append(
                    f'<div class="weightrow"><div class="top"><span>{f["label"]}</span>'
                    f"<span>{p} pt{'s' if p != 1 else ''} · {share:.1f}%</span></div>"
                    f'<div class="weighttrack"><div class="weightbar" style="width:{max(share, 1):.1f}%; '
                    f'opacity:{1 if p else 0.25}"></div></div>'
                    f'<div class="weightparts">choices {pc["choice"]} + ranking {pc["rank"]} + '
                    f'importance {pc["scale"]}</div></div>'
                )
            st.markdown("".join(rows), unsafe_allow_html=True)
            if home is not None:
                st.caption(f"Family's county: {home['county']}, {home['state']}.")
            st.write("")
            if st.button("🔄  Retake the quiz"):
                restart()
                st.rerun()

        with right:
            st.subheader("Explore the ranking")
            f1, f2, f3 = st.columns([1, 1, 1.3])
            regions = ["All regions"] + [r for r, sts in REGIONS.items() if pool["state"].isin(sts).any()]
            region = f1.selectbox("Region", regions, key="f_region")
            in_region = pool if region == "All regions" else pool[pool["state"].isin(REGIONS[region])]
            state = f2.selectbox("State", ["All states"] + sorted(in_region["state"].unique()),
                                 key=f"f_state_{region}")
            sel = in_region if state == "All states" else in_region[in_region["state"] == state]
            where = (state if state != "All states" else
                     ("the whole country" if region == "All regions" else f"the {region}"))
            max_n = min(100, len(sel))
            if max_n > 1:
                n_show = f3.slider("How many counties to show", 1, max_n, min(10, max_n),
                                   key=f"f_n_{region}_{state}")
            else:
                n_show = max_n
            shown = sel.head(n_show).copy()
            shown["medal_rank"] = shown["rank"].map(lambda r: f"{MEDALS.get(r, '')} {r:,}".strip())
            shown["here"] = range(1, len(shown) + 1)
            table_cols = ["medal_rank", "here", "place", "fit", "rent_sep2026", "job_growth_pct", "some_college_pct",
                          "comfy_months"]
            if family_fips:
                table_cols.append("family_miles")
            st.dataframe(
                shown[table_cols], hide_index=True, width="stretch",
                column_config={
                    "medal_rank": st.column_config.TextColumn("National rank"),
                    "here": st.column_config.NumberColumn(f"Rank in {where}", format="%d"),
                    "place": st.column_config.TextColumn("County"),
                    "fit": st.column_config.ProgressColumn(
                        "Fit score (0 to 100)", min_value=0, max_value=100, format="%.1f"
                    ),
                    "rent_sep2026": st.column_config.NumberColumn("Rent ($/month)", format="$%.0f"),
                    "job_growth_pct": st.column_config.NumberColumn("Job growth (%)", format="%.1f%%"),
                    "some_college_pct": st.column_config.NumberColumn("Some college (%)", format="%.1f%%"),
                    "comfy_months": st.column_config.NumberColumn(f"Comfortable months ({lo}-{hi} °F)", format="%d of 12"),
                    "family_miles": st.column_config.NumberColumn("Miles to family", format="%.0f mi"),
                },
            )
            top_here = sel.iloc[0]
            st.caption(
                f"Showing the top {len(shown):,} of the {len(sel):,} ranked counties in {where}. "
                f"\"National rank\" is the county's place among all {len(pool):,} ranked counties (medals mark "
                f"the national top 3); the next column is its place within {where}. The best fit in {where} is "
                f"{top_here['place']}, #{top_here['rank']:,} nationally with a fit score of {top_here['fit']:.1f}."
            )
            out_cols = ["rank", "fips", "county", "state", "fit"] + [FACTORS[k]["col"] for k in keys] + \
                       [f"score_{k}" for k in active]
            st.download_button("⬇  Download your full ranking (CSV)", pool[out_cols].round(2).to_csv(index=False),
                               file_name="zib_county_ranking.csv", mime="text/csv")

        # chart: what drives each shown county's fit score
        bars = shown.head(25).iloc[::-1]
        fig = go.Figure()
        for key, w in active.items():
            fig.add_bar(
                y=bars["rank"].map(lambda r: f"#{r:,}") + " " + bars["place"],
                x=w * bars[f"score_{key}"] / total,
                orientation="h", name=FACTORS[key]["label"], marker_color=FACTOR_COLORS[key],
                hovertemplate="%{y}<br>" + FACTORS[key]["label"] + ": %{x:.1f} points<extra></extra>",
            )
        fig.update_layout(barmode="stack", title=f"What drives the fit score: top {len(bars)} in {where}",
                          xaxis_title="Points added to the fit score (0 to 100)", yaxis_title="")
        fig.update_xaxes(range=[0, 100])
        st.plotly_chart(style_fig(fig, 150 + 30 * len(bars)), width="stretch")
        contrib = {k: (w * shown[f"score_{k}"] / total).mean() for k, w in active.items()}
        lead_k = max(contrib, key=contrib.get)
        first = bars.iloc[-1]
        first_parts = {k: w * first[f"score_{k}"] / total for k, w in active.items()}
        first_k = max(first_parts, key=first_parts.get)
        st.caption(
            f"Each bar is one county's fit score, split into the points each factor adds (the factor's share "
            f"of your weights × the county's percentile score on it); a factor can add at most its share. "
            f"Across these counties, {FACTORS[lead_k]['label'].lower()} adds the most, {contrib[lead_k]:.1f} "
            f"points on average. For {first['place']}, {FACTORS[first_k]['label'].lower()} adds "
            f"{first_parts[first_k]:.1f} of its {first['fit']:.1f} points."
            + (" Only the first 25 are drawn." if len(shown) > 25 else "")
        )

        # states: each state's place is set by its best ranked county
        st.subheader(f"How the states rank in {'the whole country' if region == 'All regions' else 'the ' + region}")
        best_rows = in_region.loc[in_region.groupby("state")["fit"].idxmax()]
        states = (in_region.groupby("state")
                  .agg(avg_fit=("fit", "mean"), counties=("fit", "size"))
                  .join(best_rows.set_index("state")[["place", "fit", "rank"]])
                  .sort_values("fit", ascending=False).reset_index())
        states.insert(0, "state_rank", range(1, len(states) + 1))
        n_states = len(states)
        if n_states > 1:
            m_states = st.slider("How many states to show", 1, min(51, n_states), min(15, n_states),
                                 key=f"f_ns_{region}")
        else:
            m_states = n_states
        sv = states.head(m_states).iloc[::-1]
        colors = ["#FFD166" if s_ == state else "#7CFF6B" for s_ in sv["state"]]
        fig = go.Figure()
        fig.add_bar(y=sv["state"], x=sv["fit"], orientation="h", marker_color=colors, name="Best county's fit score",
                    customdata=np.stack([sv["place"], sv["rank"].astype(str)], axis=-1),
                    hovertemplate="%{y}: best county %{customdata[0]} (#%{customdata[1]}), fit %{x:.1f}<extra></extra>")
        fig.add_scatter(y=sv["state"], x=sv["avg_fit"], mode="markers", name="Average fit of its ranked counties",
                        marker=dict(symbol="diamond", size=11, color="#FF6BD6", line=dict(width=1, color="#05060F")),
                        hovertemplate="%{y}: average fit %{x:.1f}<extra></extra>")
        fig.update_layout(title=f"Top {len(sv)} states by their best county's fit score",
                          xaxis_title="Fit score (0 to 100)", yaxis_title="")
        fig.update_xaxes(range=[0, 100])
        st.plotly_chart(style_fig(fig, 150 + 28 * len(sv)), width="stretch")
        lead = states.iloc[0]
        avg_lead = states.loc[states["avg_fit"].idxmax()]
        spread = (states["fit"] - states["avg_fit"]).idxmax()
        st.caption(
            f"A state's place is set by its single best-fitting county, since you only need one place to "
            f"live. Green bars show that best county's fit score; pink diamonds show the average across all "
            f"of the state's ranked counties. {lead['state']} leads because {lead['place']} scores "
            f"{lead['fit']:.1f}. {avg_lead['state']} has the highest average ({avg_lead['avg_fit']:.1f} over "
            f"{avg_lead['counties']} ranked counties). The widest gap between best and average is in "
            f"{states.loc[spread, 'state']}, meaning its counties differ the most."
            + (f" {state} is highlighted in gold." if state != "All states" and state in set(sv["state"]) else "")
        )
        st.dataframe(
            states.head(m_states)[["state_rank", "state", "place", "fit", "rank", "avg_fit", "counties"]],
            hide_index=True, width="stretch",
            column_config={
                "state_rank": st.column_config.NumberColumn("State rank", format="%d"),
                "state": st.column_config.TextColumn("State"),
                "place": st.column_config.TextColumn("Best county"),
                "fit": st.column_config.NumberColumn("Best county's fit (0 to 100)", format="%.1f"),
                "rank": st.column_config.NumberColumn("Its national rank", format="%d"),
                "avg_fit": st.column_config.NumberColumn("Average fit of its counties (0 to 100)", format="%.1f"),
                "counties": st.column_config.NumberColumn("Ranked counties", format="%d"),
            },
        )
        st.caption("The same states as the chart, as a table. \"Ranked counties\" counts the state's counties "
                   "that have a value on every factor you weighted.")

    # ----- comparison -----
    with tab_cmp:
        st.subheader("Compare two counties")
        st.caption(f"Pick any two of the {len(pool):,} counties in your ranking: first the state, then the "
                   f"county. It starts with your #1 and #2.")
        pool_states = sorted(pool["state"].unique())

        def pick_county(col, label, default, key):
            """Pick a state, then a county in it (A to Z, with its rank). Starts on the default county."""
            with col:
                st.markdown(f"**{label}**")
                s1, s2 = st.columns([1, 2.2])
                stt = s1.selectbox("State", pool_states, index=pool_states.index(default["state"]),
                                   key=f"{key}_state")
                opts = pool[pool["state"] == stt].sort_values("county")
                names = dict(zip(opts["fips"], opts["county"] + "   (#" + opts["rank"].map("{:,}".format) + ")"))
                ids = opts["fips"].tolist()
                fips = s2.selectbox("County (A to Z, #rank)", ids, format_func=names.get,
                                    index=ids.index(default["fips"]) if default["fips"] in ids else 0,
                                    key=f"{key}_county_{stt}")
                return pool[pool["fips"] == fips].iloc[0]

        c1, c2 = st.columns(2, gap="large")
        a = pick_county(c1, "First county", pool.iloc[0], "cmp_a")
        b = pick_county(c2, "Second county", pool.iloc[min(1, len(pool) - 1)], "cmp_b")
        a_name, b_name = a["place"], b["place"]
        if a_name == b_name:
            st.info("You picked the same county twice. Choose a different second county.")
        else:
            m1, m2 = st.columns(2)
            m1.metric(f"{a_name} · fit score, 0 to 100 (rank #{a['rank']:,} of {len(pool):,})", f"{a['fit']:.1f}")
            m2.metric(f"{b_name} · fit score, 0 to 100 (rank #{b['rank']:,} of {len(pool):,})", f"{b['fit']:.1f}")

            rows, wins = [], {a_name: 0, b_name: 0}
            for key in keys:
                f = FACTORS[key]
                va, vb = a[f["col"]], b[f["col"]]
                if pd.isna(va) or pd.isna(vb):
                    winner = "—"
                elif va == vb:
                    winner = "Tie"
                else:
                    winner = a_name if (va < vb if f["better"] == "lower" else va > vb) else b_name
                    if key in active:
                        wins[winner] += 1
                better = "closer" if key == "family" else f["better"]
                rows.append([f["label"], f"{points[key]} pt{'s' if points[key] != 1 else ''}",
                             fmt(key, va), fmt(key, vb), better, winner])
            st.markdown(
                f'<div class="transmission"><b>SCOREBOARD</b> on the factors you weighted: '
                f"{a_name} wins <b>{wins[a_name]}</b>, {b_name} wins <b>{wins[b_name]}</b>.</div>",
                unsafe_allow_html=True,
            )
            st.write("")
            st.dataframe(
                pd.DataFrame(rows, columns=["Factor", "Your weight (points)", a_name, b_name, "Better when", "Winner"]),
                hide_index=True, width="stretch",
            )
            st.caption("Each row is one factor: its weight from your answers, both counties' actual values, "
                       "which direction is better, and which county wins. The scoreboard above counts only "
                       "the factors you gave at least one point.")

            # chart 1: who wins on each factor
            labels = [FACTORS[k]["label"] for k in active]
            diffs = [a[f"score_{k}"] - b[f"score_{k}"] for k in active]
            fig = go.Figure(go.Bar(
                y=labels, x=diffs, orientation="h",
                marker_color=["#7CFF6B" if d > 0 else "#C9A8FF" for d in diffs],
                text=[f"{a_name} by {d:.0f}" if d > 0 else (f"{b_name} by {-d:.0f}" if d < 0 else "Tie")
                      for d in diffs],
                textposition="auto", hovertemplate="%{y}: %{text}<extra></extra>",
            ))
            fig.add_vline(x=0, line_color="#E4F5E6", line_width=1)
            fig.update_layout(title="Who wins on each factor (lead in percentile score)",
                              xaxis_title=f"◀ {b_name} ahead · points of percentile score · {a_name} ahead ▶",
                              yaxis_title="", showlegend=False)
            fig.update_xaxes(range=[-100, 100])
            st.plotly_chart(style_fig(fig, 340), width="stretch")
            a_ahead = [FACTORS[k]["label"].lower() for k, d in zip(active, diffs) if d > 0]
            b_ahead = [FACTORS[k]["label"].lower() for k, d in zip(active, diffs) if d < 0]
            big_i = int(np.argmax(np.abs(diffs)))
            big_k = list(active)[big_i]
            st.caption(
                "Each bar shows how far apart the two counties are on one factor, in percentile points: "
                f"green bars to the right mean {a_name} is ahead, purple bars to the left mean {b_name} is ahead. "
                f"{a_name} leads on {', '.join(a_ahead) or 'nothing'}; {b_name} leads on {', '.join(b_ahead) or 'nothing'}. "
                f"The biggest gap is {FACTORS[big_k]['label'].lower()}, {abs(diffs[big_i]):.0f} points. "
                "A big lead on a factor with little weight can still matter less than a small lead on a heavy one."
            )

            # chart 2 and 3: rent over time and weather
            r1, r2 = st.columns(2)
            with r1:
                hist = load_rent_history(RENT_HISTORY.stat().st_mtime)
                fig = go.Figure()
                for c, color in ((a, "#7CFF6B"), (b, "#C9A8FF")):
                    row = hist[hist["fips"] == c["fips"]]
                    if len(row):
                        s = row.drop(columns="fips").iloc[0]
                        fig.add_scatter(x=pd.to_datetime(s.index), y=s.values, mode="lines", name=c["place"],
                                        line=dict(color=color, width=3, shape="hv"),
                                        hovertemplate="%{x|%b %Y}: $%{y:,.0f}<extra>" + c["place"] + "</extra>")
                fig.update_layout(title="Typical monthly rent over time", yaxis_title="Rent ($ per month)",
                                  xaxis_title="Month (Zillow, Jan 2015 to Sep 2026)")
                st.plotly_chart(style_fig(fig, 380), width="stretch")
                starts = []
                for c in (a, b):
                    row = hist[hist["fips"] == c["fips"]].drop(columns="fips")
                    vals = row.iloc[0].dropna() if len(row) else pd.Series(dtype=float)
                    if vals.empty:
                        starts.append(f"{c['place']} has no Zillow rent history")
                    else:
                        v0, v1 = vals.iloc[0], vals.iloc[-1]
                        starts.append(f"{c['place']} went from ${v0:,.0f} in {pd.Timestamp(vals.index[0]):%b %Y} "
                                      f"to ${v1:,.0f} in {pd.Timestamp(vals.index[-1]):%b %Y} ({(v1 / v0 - 1) * 100:+.0f}%)")
                st.caption("Each line is the typical monthly rent Zillow observed for that county; a line starts "
                           "when Zillow began reporting the county. " + "; ".join(starts) + ".")
            with r2:
                fig = go.Figure()
                fig.add_hrect(y0=lo, y1=hi, fillcolor="#7CFF6B", opacity=0.08, line_width=0,
                              annotation_text=f"your range: {lo} to {hi} °F", annotation_position="top left")
                summary = []
                for c, color in ((a, "#7CFF6B"), (b, "#C9A8FF")):
                    if pd.notna(c["temp_jan"]):
                        temps = pd.Series(c[TEMP_COLS].astype(float).values, index=MONTHS)
                        fig.add_scatter(x=MONTH_LABELS, y=temps.values, mode="lines+markers", name=c["place"],
                                        line=dict(color=color, width=3), marker=dict(symbol="square", size=8),
                                        hovertemplate="%{x}: %{y:.1f} °F<extra>" + c["place"] + "</extra>")
                        summary.append(f"{c['place']}: {fmt('weather', c['comfy_months'])} comfortable, "
                                       f"{temps.mean():.1f} °F average, "
                                       f"{temps.max():.1f} °F in {MONTH_LABELS[temps.values.argmax()]}, "
                                       f"{temps.min():.1f} °F in {MONTH_LABELS[temps.values.argmin()]}")
                    else:
                        summary.append(f"{c['place']}: no NOAA temperature data")
                fig.update_layout(title="Average temperature by month, 2015 to 2024",
                                  yaxis_title="Average temperature (°F)", xaxis_title="Month (NOAA)")
                st.plotly_chart(style_fig(fig, 380), width="stretch")
                extra = ""
                if pd.notna(a["temp_jan"]) and pd.notna(b["temp_jan"]):
                    ta, tb = a[TEMP_COLS].astype(float), b[TEMP_COLS].astype(float)
                    warmer = a_name if ta.mean() > tb.mean() else b_name
                    swing = a_name if (ta.max() - ta.min()) > (tb.max() - tb.min()) else b_name
                    extra = (f" {warmer} is warmer over the year by {abs(ta.mean() - tb.mean()):.1f} °F on average, "
                             f"and {swing} has the bigger swing between summer and winter.")
                st.caption("Each line is the county's average temperature in each month, averaged over the ten "
                           f"years 2015 to 2024; the shaded band is your comfortable range ({lo} to {hi} °F), and "
                           "the months inside it are the ones the weather factor counts. " + " · ".join(summary)
                           + "." + extra)
            st.caption("The rent history is shown for comparison only. Rent in the fit score is the September "
                       "2026 value, and the weather factor counts the months inside your range.")

    # ----- map -----
    with tab_map:
        st.subheader("Fit score across the country")
        geo = load_geo(GEO.stat().st_mtime)["features"]
        ranked_ids = set(pool["fips"])
        feats_ranked = {"type": "FeatureCollection", "features": [f for f in geo if f["id"] in ranked_ids]}
        feats_other = {"type": "FeatureCollection", "features": [f for f in geo if f["id"] not in ranked_ids]}
        top3 = pool.head(3)
        feats_top3 = {"type": "FeatureCollection", "features": [f for f in geo if f["id"] in set(top3["fips"])]}
        other = data[~data["fips"].isin(ranked_ids)]

        fig = go.Figure()
        fig.add_choropleth(
            geojson=feats_other, featureidkey="id", locations=other["fips"], z=[0] * len(other),
            colorscale=[[0, "#1B2233"], [1, "#1B2233"]], showscale=False, marker_line_color="#2C3A6B",
            marker_line_width=0.3, name="Not ranked (missing data)", showlegend=True,
            text=other["county"] + ", " + other["state"],
            hovertemplate="%{text}<br>Not ranked: no value for a factor you weighted<extra></extra>",
        )
        custom = np.stack([pool["place"], pool["rank"].astype(str),
                           pool["rent_sep2026"].map(lambda v: fmt("rent", v)),
                           pool["job_growth_pct"].map(lambda v: fmt("jobs", v)),
                           pool["some_college_pct"].map(lambda v: fmt("edu", v)),
                           pool["comfy_months"].map(lambda v: fmt("weather", v))], axis=-1)
        fig.add_choropleth(
            geojson=feats_ranked, featureidkey="id", locations=pool["fips"], z=pool["fit"],
            zmin=float(pool["fit"].min()), zmax=float(pool["fit"].max()),
            colorscale=[[0, "#0B2A14"], [0.5, "#2F7A2A"], [1, "#B6FF9E"]], marker_line_color="#05060F",
            marker_line_width=0.3, customdata=custom, name="Ranked counties",
            colorbar=dict(title=dict(text="Fit score<br>(0 to 100)"), thickness=12, len=0.55, x=1.0),
            hovertemplate=("<b>%{customdata[0]}</b><br>Rank #%{customdata[1]} · fit score %{z:.1f}"
                           "<br>Rent: %{customdata[2]}<br>Job growth: %{customdata[3]}"
                           "<br>Some college: %{customdata[4]}<br>Comfortable months: %{customdata[5]}<extra></extra>"),
        )
        fig.add_choropleth(
            geojson=feats_top3, featureidkey="id", locations=top3["fips"], z=[1] * len(top3),
            colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False,
            marker_line_color="#FFB86B", marker_line_width=3, hoverinfo="skip", showlegend=False,
        )
        fig.add_scattergeo(  # legend entry only: an amber outlined square for the top 3
            lat=[None], lon=[None], mode="markers", name="Your top 3 (amber outline)",
            marker=dict(size=12, symbol="square-open", color="#FFB86B", line=dict(width=3)),
        )
        top25 = pool.head(25)
        fig.add_scattergeo(
            lat=top25["lat"], lon=top25["lon"], mode="markers", name="Top 25 (white squares)",
            marker=dict(size=7, color="#FFFFFF", symbol="square", line=dict(width=1, color="#05060F")),
            text="#" + top25["rank"].astype(str) + " " + top25["place"] + " · fit " + top25["fit"].round(1).astype(str),
            hoverinfo="text",
        )
        best = pool.iloc[0]
        fig.add_scattergeo(lat=[best["lat"]], lon=[best["lon"]], mode="text", text=["🚩"],
                           textfont=dict(size=26), textposition="top right", name=f"#1 pick: {best['place']}",
                           hovertext=[f"#1 {best['place']} · fit {best['fit']:.1f}"], hoverinfo="text")
        if home is not None:
            fig.add_scattergeo(lat=[home["lat"]], lon=[home["lon"]], mode="markers",
                               marker=dict(size=15, symbol="star", color="#FF6BD6", line=dict(width=1, color="#05060F")),
                               name="Your family's county", hovertext=[f"Family: {home['county']}, {home['state']}"],
                               hoverinfo="text")
        fig.update_geos(scope="usa", bgcolor="rgba(0,0,0,0)", showland=True, landcolor="#1B2233",
                        showlakes=True, lakecolor="#05060F", subunitcolor="#3A4675", subunitwidth=1)
        fig.update_layout(title="Every county, shaded by how well it fits you",
                          legend=dict(orientation="h", yanchor="top", y=-0.02, x=0))
        style_fig(fig, 640).update_layout(legend=dict(orientation="h", yanchor="top", y=-0.02, x=0))
        st.plotly_chart(fig, width="stretch")
        st.caption(
            f"Each of the {len(pool):,} ranked counties is shaded by its fit score: the brighter the green, "
            f"the better it fits your answers. Amber outlines mark your top three, the flag marks your #1 "
            f"({best['place']}), and white squares mark your top 25. Dark gray counties are not ranked "
            f"because they have no value for at least one factor you weighted, usually rent. "
            f"Your top 25 are spread across {top25['state'].nunique()} states, most of them in "
            f"{top25['state'].value_counts().index[0]} ({top25['state'].value_counts().iloc[0]}). "
            f"Hover over any county for its numbers."
        )

    # ----- methodology -----
    with tab_how:
        how_it_works(counties)
