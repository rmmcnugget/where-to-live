"""Where should a finance graduate live? An alien relocation office.

The visitor answers a short alien-themed quiz. Every answer gives one point
to one factor; a factor's weight is the number of points it collected.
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

from ui_fx import console_strip, story_intro, ufo_meter

DATA = Path(__file__).parent / "data" / "county_table.csv"
GEO = Path(__file__).parent / "data" / "counties_geo.json"

# One entry per factor: column, plain label, unit, direction, source.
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

# The quiz. Each answer gives one point to the factor named after it.
# Questions marked needs_family are skipped when the visitor has no family on Earth.
QUESTIONS = [
    dict(q="Your mothership's fuel budget is tight. Where do the credits go first?", answers=[
        ("The cheapest landing pad on the planet", "rent"),
        ("Wherever the hiring beacons are blinking", "jobs"),
        ("Near the smartest life forms we can find", "edu"),
        ("Within range of the elders' home base", "family"),
    ]),
    dict(q="An Earthling landlord offers a huge pod for very little gold, but the area's job signals are faint. You...", answers=[
        ("Take the pod. Credits are credits.", "rent"),
        ("Decline. I go where careers are growing.", "jobs"),
    ]),
    dict(q="The holiday cycle arrives, and the elders expect you at the feast.", needs_family=True, answers=[
        ("I'll be there in an hour, every single time.", "family"),
        ("They can send a hologram. I'd rather have cheaper rent.", "rent"),
    ]),
    dict(q="You need a co-pilot for a late-night spreadsheet mission. Where do you find one?", answers=[
        ("In a town full of over-educated Earthlings", "edu"),
        ("At a fast-growing firm on a hiring spree", "jobs"),
    ]),
    dict(q="Choose your neighbors.", answers=[
        ("Professors and engineers who debate black holes", "edu"),
        ("Anyone at all, as long as the rent stays low", "rent"),
        ("My own family, a short drive away", "family"),
    ]),
    dict(q="Your probe finds a booming town where new jobs appear daily, but it is far from your family.", needs_family=True, answers=[
        ("Launch immediately.", "jobs"),
        ("Stay within range of the home signal.", "family"),
    ]),
    dict(q="With your first Earth paycheck, you most want to...", answers=[
        ("Stack credits by keeping rent low", "rent"),
        ("Keep learning, surrounded by learners", "edu"),
        ("Climb the career ladder at warp speed", "jobs"),
    ]),
    dict(q="Final transmission. What would make you phone home in despair?", answers=[
        ("Paying half my salary in rent", "rent"),
        ("A job market going nowhere", "jobs"),
        ("Being light-years from my family", "family"),
        ("Nobody nearby to talk finance with", "edu"),
    ]),
]

PERSONAS = {
    "rent": ("THE THRIFTY SAUCER", "You came to Earth to stack credits, not to hand them to landlords."),
    "jobs": ("THE HYPERDRIVE HUSTLER", "You follow the hiring beacons wherever they blink."),
    "edu": ("THE BRAIN COLLECTOR", "You want neighbors who can keep up with your spreadsheets."),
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


def quiz_questions():
    """The questions this visitor sees, which depends on whether they have family on Earth."""
    if st.session_state.family_fips is None:
        return [q for q in QUESTIONS if not q.get("needs_family")]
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
def load_geo():
    with open(GEO, encoding="utf-8") as f:
        return json.load(f)


MAP_COLORS = [[0, "#14361d"], [1, "#7CFF6B"]]


def style_map(fig, height):
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      dragmode=False, font=dict(family="VT323, monospace", size=18),
                      hoverlabel=dict(bgcolor="#05060F", bordercolor="#7CFF6B", font_color="#7CFF6B"))
    return fig


def state_map():
    """All states, glowing on the viewport. Clicking one picks it."""
    states = sorted(s for s in load_counties()["state"].unique() if s != "PR")
    fig = go.Figure(go.Choropleth(
        locations=states, z=[1] * len(states), locationmode="USA-states", colorscale=MAP_COLORS,
        zmin=0, zmax=2, showscale=False, marker_line_color="#7CFF6B", marker_line_width=1.5,
        hovertemplate="%{location}<extra>CLICK TO SCAN</extra>",
    ))
    fig.update_geos(scope="usa", bgcolor="rgba(0,0,0,0)", showlakes=False, showland=True, landcolor="#0F1633")
    return style_map(fig, 440)


def county_map(state, selected):
    """One state's counties, zoomed in. The selected county glows bright green."""
    feats = [f for f in load_geo()["features"] if f["properties"]["state"] == state]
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


FACTOR_COLORS = {"rent": "#7CFF6B", "jobs": "#C9A8FF", "edu": "#4FD1FF", "family": "#FFB86B"}


def fmt(key, v):
    """A factor value written out with its unit."""
    if pd.isna(v):
        return "no reading"
    return {"rent": f"${v:,.0f} per month", "jobs": f"{v:+.1f}%", "edu": f"{v:.1f}%",
            "family": f"{v:,.0f} miles"}[key]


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
    have = {k: int(counties[f["col"]].notna().sum()) for k, f in FACTORS.items() if k != "family"}
    all3 = int(counties[[FACTORS[k]["col"] for k in have]].notna().all(axis=1).sum())
    pr = counties[counties["state"] == "PR"]
    extreme = counties[counties["job_growth_pct"].abs() > 50]
    top_job = counties.loc[counties["job_growth_pct"].idxmax()]
    offered = {k: sum(any(f == k for _, f in q["answers"]) for q in QUESTIONS) for k in FACTORS}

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
        ["Educated neighbors", "Share of adults aged 25 to 44 with some education after high school, in percent",
         "higher", "County Health Rankings & Roadmaps, 2025 release", f"{have['edu']:,}"],
        ["Close to family", "Straight-line distance from each county's center point to the center of your "
         "family's county, in miles", "closer", "Census Bureau county gazetteer, 2025", f"{n:,}"],
    ], columns=["Factor", "What it measures", "Better when", "Source and date", "Counties with a value"])
    st.dataframe(table, hide_index=True, width="stretch")

    st.markdown(
        f"""
**How your answers become weights.** The quiz has {len(QUESTIONS)} trade-off questions
({sum(not q.get('needs_family') for q in QUESTIONS)} if you have no family on this planet, because
the two family questions are skipped and family answers are hidden). Every answer gives **one point**
to one factor. A factor's **weight is its number of points**, and its share of the fit score is its
points divided by all your points. A factor with 0 points is left out of the ranking. The results
screen shows every factor's points and share.

**How the fit score is computed.**
1. Keep only the counties that have a value on every factor with a weight above 0.
2. Give each kept county a **percentile score** from 0 to 100 on each factor. When lower is better
   (rent, distance), the score is the percent of kept counties whose value is at or above the
   county's own. When higher is better (job growth, education), it is the percent at or below.
   The best county on a factor scores 100.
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
  education all filled in.
- **Counties with a blank are left out**, not given a score of zero. Education is blank for
  {n - have['edu']:,} counties and job growth for {n - have['jobs']:,}. The {len(pr)} Puerto Rico
  municipios have no rent or education values, so they appear only when neither factor is weighted.
- **Small counties can have extreme job growth.** {len(extreme)} counties changed by more than 50% in
  either direction; {top_job['county']}, {top_job['state']} grew {top_job['job_growth_pct']:.0f}%. In a
  county with very few workers, a handful of new jobs is a huge percent change. Percentile scores stop
  one extreme value from swamping the others, but such counties can still rank high.
- **Scores are relative.** A percentile score compares a county only with the other counties kept in
  your ranking, so the same county can score differently for different visitors.
- **The data years differ:** rent is from September 2026, job growth covers 2018 to 2023, and the
  2025 education figures come from survey data collected in earlier years.
- **Distance is a straight line** between county center points, not driving distance or time.
- **The quiz is not perfectly balanced.** Rent and job growth each appear as an answer in
  {offered['rent']} and {offered['jobs']} questions, education in {offered['edu']} and family in
  {offered['family']}, so a visitor who answers at random leans slightly toward rent and jobs.
- **Connecticut** uses its 9 planning regions as county equivalents in the 2025 codes; all three
  sources report values for them.
"""
    )


counties = load_counties()
if "step" not in st.session_state:
    restart(story=True)

# ---------- header ----------
st.markdown('<div class="tag">XENO-RELOCATION OFFICE · EARTH DIVISION</div>', unsafe_allow_html=True)
st.title("Where should a finance graduate live?")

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
        st.iframe(console_strip(msg), height=150)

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

# ---------- steps 1..n: the trade-off questions ----------
elif step <= len(questions):
    item = questions[step - 1]
    st.iframe(ufo_meter(step, len(questions), "dodge"), height=300)
    st.markdown(f'<div class="question" id="q{step}">{item["q"]}</div>', unsafe_allow_html=True)
    choices = [(t, f) for t, f in item["answers"] if f != "family" or st.session_state.family_fips]
    for i, (text, factor) in enumerate(choices):
        if st.button(text, key=f"s{step}a{i}", width="stretch"):
            st.session_state.answers.append(factor)
            st.session_state.step += 1
            st.rerun()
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
    keys = ["rent", "jobs", "edu"] + (["family"] if family_fips else [])
    points = {k: st.session_state.answers.count(k) for k in keys}
    active = {k: p for k, p in points.items() if p > 0}
    total = sum(active.values())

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
    pool = score_pool(data, active)

    tab_rank, tab_cmp, tab_map, tab_how = st.tabs(
        ["🏆  Ranking", "⚖️  Compare two counties", "🗺️  Map", "📖  How this works"]
    )

    # ----- ranking -----
    with tab_rank:
        left, right = st.columns([1, 1.6], gap="large")
        with left:
            st.subheader("Your weights")
            st.caption("Each answer gave one point to one factor. A factor's weight is its points; "
                       "its share of the fit score is its points divided by all points.")
            rows = []
            for key in keys:
                f = FACTORS[key]
                p = points[key]
                share = p / total * 100
                rows.append(
                    f'<div class="weightrow"><div class="top"><span>{f["label"]}</span>'
                    f"<span>{p} pt{'s' if p != 1 else ''} · {share:.1f}%</span></div>"
                    f'<div class="weighttrack"><div class="weightbar" style="width:{max(share, 1):.1f}%; '
                    f'opacity:{1 if p else 0.25}"></div></div></div>'
                )
            st.markdown("".join(rows), unsafe_allow_html=True)
            if home is not None:
                st.caption(f"Home signal: {home['county']}, {home['state']}.")
            st.write("")
            if st.button("🔄  Retake the probe"):
                restart()
                st.rerun()

        with right:
            st.subheader("Scan results: your top 10 counties")
            left_out = len(data) - len(pool)
            st.markdown(
                f'<div class="transmission">Scanned <b>{len(pool):,}</b> of {len(data):,} counties. '
                f"{left_out:,} were left out because our sensors have no reading for at least one "
                f"factor in your weights (most often rent, which Zillow reports for only 1,358 counties).</div>",
                unsafe_allow_html=True,
            )
            st.write("")
            show = pool.head(10)
            table_cols = ["rank", "place", "fit", "rent_sep2026", "job_growth_pct", "some_college_pct"]
            if family_fips:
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

        # chart: what drives each top county's fit score
        fig = go.Figure()
        top10 = pool.head(10).iloc[::-1]
        for key, w in active.items():
            fig.add_bar(
                y=top10["rank"].astype(str) + ". " + top10["place"],
                x=w * top10[f"score_{key}"] / total,
                orientation="h", name=FACTORS[key]["label"], marker_color=FACTOR_COLORS[key],
                hovertemplate="%{y}<br>" + FACTORS[key]["label"] + ": %{x:.1f} points<extra></extra>",
            )
        fig.update_layout(barmode="stack", title="What drives each top county's fit score",
                          xaxis_title="Points added to the fit score (0 to 100)", yaxis_title="")
        fig.update_xaxes(range=[0, 100])
        st.plotly_chart(style_fig(fig, 430), width="stretch")
        st.caption("Each bar is one county's fit score, split into the points each factor adds "
                   "(the factor's weight share × the county's percentile score on it).")

    # ----- comparison -----
    with tab_cmp:
        st.subheader("Compare two counties")
        st.caption(f"Pick any two of the {len(pool):,} counties in your ranking.")
        options = pool["place"].tolist()
        c1, c2 = st.columns(2)
        a_name = c1.selectbox("First county", options, index=0, key="cmp_a")
        b_name = c2.selectbox("Second county", options, index=min(1, len(options) - 1), key="cmp_b")
        a = pool[pool["place"] == a_name].iloc[0]
        b = pool[pool["place"] == b_name].iloc[0]
        same = a_name == b_name
        if same:
            st.info("You picked the same county twice. Choose a different second county.")

        if not same:
            m1, m2 = st.columns(2)
            m1.metric(f"{a_name} · fit score (rank #{a['rank']:,} of {len(pool):,})", f"{a['fit']:.1f}")
            m2.metric(f"{b_name} · fit score (rank #{b['rank']:,} of {len(pool):,})", f"{b['fit']:.1f}")

            rows = []
            for key in keys:
                f = FACTORS[key]
                va, vb = a[f["col"]], b[f["col"]]
                if pd.isna(va) or pd.isna(vb) or va == vb:
                    winner = "Tie" if va == vb else "—"
                else:
                    a_wins = va < vb if f["better"] == "lower" else va > vb
                    winner = a_name if a_wins else b_name
                better = {"lower": "lower", "higher": "higher"}[f["better"]]
                if key == "family":
                    better = "closer"
                rows.append([f["label"], f"{points[key]} pt{'s' if points[key] != 1 else ''}", fmt(key, va), fmt(key, vb), better, winner])
            st.dataframe(
                pd.DataFrame(rows, columns=["Factor", "Your weight", a_name, b_name, "Better when", "Winner"]),
                hide_index=True, width="stretch",
            )

            fig = go.Figure()
            labels = [FACTORS[k]["label"] for k in active]
            fig.add_bar(x=labels, y=[a[f"score_{k}"] for k in active], name=a_name, marker_color="#7CFF6B",
                        hovertemplate="%{x}: %{y:.1f}<extra>" + a_name + "</extra>")
            fig.add_bar(x=labels, y=[b[f"score_{k}"] for k in active], name=b_name, marker_color="#C9A8FF",
                        hovertemplate="%{x}: %{y:.1f}<extra>" + b_name + "</extra>")
            fig.update_layout(barmode="group", title="Percentile score on each factor you weighted",
                              yaxis_title="Percentile score (0 to 100, 100 = best)", xaxis_title="")
            fig.update_yaxes(range=[0, 100])
            st.plotly_chart(style_fig(fig, 400), width="stretch")

    # ----- map -----
    with tab_map:
        st.subheader("Where your top 25 counties are")
        top25 = pool.head(25)
        fig = go.Figure()
        fig.add_scattergeo(
            lat=top25["lat"], lon=top25["lon"], mode="markers",
            marker=dict(size=top25["fit"] / 5 + 4, color=top25["fit"], cmin=top25["fit"].min(), cmax=100,
                        colorscale=[[0, "#C9A8FF"], [1, "#7CFF6B"]], line=dict(width=1, color="#05060F"),
                        colorbar=dict(title="Fit score")),
            text=top25["rank"].astype(str) + ". " + top25["place"] + "<br>Fit score " + top25["fit"].round(1).astype(str),
            hoverinfo="text", name="Top 25 counties",
        )
        if home is not None:
            fig.add_scattergeo(lat=[home["lat"]], lon=[home["lon"]], mode="markers+text",
                               marker=dict(size=16, symbol="star", color="#FFB86B"),
                               text=["Home signal"], textposition="top center", hoverinfo="text",
                               name="Your family's county")
        fig.update_geos(scope="usa", bgcolor="rgba(0,0,0,0)", landcolor="#0F1633", lakecolor="#05060F",
                        subunitcolor="#2c3a6b", showlakes=True)
        fig.update_layout(title="Top 25 counties by fit score (bigger and greener = better fit)")
        st.plotly_chart(style_fig(fig, 520), width="stretch")
        st.caption("Each dot is a county's center point. Alaska, Hawaii and Puerto Rico appear only if "
                   "they reach your top 25.")

    # ----- methodology -----
    with tab_how:
        how_it_works(counties)
