"""Where should a finance graduate live? An alien relocation office.

The visitor answers a short alien-themed quiz. Every answer gives one point
to one factor; a factor's weight is the number of points it collected.
The fit score is the weighted average of each county's percentile scores.

Run on your laptop with:  streamlit run app.py
Data: data/county_table.csv, built by scripts/build_county_table.py
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DATA = Path(__file__).parent / "data" / "county_table.csv"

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

/* quiz */
.probe-count { font-family: 'Orbitron', sans-serif; letter-spacing: 0.25em; font-size: 0.8rem; color: #C9A8FF; }
.question {
  font-family: 'Orbitron', sans-serif; font-size: 1.45rem; line-height: 1.45; color: #E4F5E6;
  margin: 0.6rem 0 1.2rem 0; animation: beamin 0.6s ease-out;
}
@keyframes beamin { from { opacity: 0; transform: translateY(14px); filter: blur(4px); }
                    to { opacity: 1; transform: translateY(0); filter: blur(0); } }
div.stButton > button {
  width: 100%; min-height: 3.4rem; text-align: left; justify-content: flex-start;
  background: #0F1633; color: #E4F5E6; border: 1px solid #7CFF6B55; border-radius: 10px;
  font-family: 'Space Mono', monospace; transition: all 0.15s ease;
}
div.stButton > button:hover {
  border-color: #7CFF6B; color: #7CFF6B; box-shadow: 0 0 14px #7CFF6B66; transform: translateX(4px);
}

/* results */
.persona {
  text-align: center; padding: 1.4rem; border: 1px solid #C9A8FF88; border-radius: 12px;
  background: radial-gradient(ellipse at top, #2a1a4a 0%, #0F1633 70%); animation: beamin 0.8s ease-out;
}
.persona .name { font-family: 'Orbitron', sans-serif; font-size: 2rem; color: #7CFF6B;
  text-shadow: 0 0 18px #7CFF6B99; letter-spacing: 0.08em; }
.persona .line { color: #CDEFD0; margin-top: 0.4rem; }
.weightbar { height: 10px; border-radius: 5px; background: linear-gradient(90deg, #7CFF6B, #C9A8FF);
  box-shadow: 0 0 8px #7CFF6B88; }
.weightrow { margin: 0.55rem 0; font-size: 0.9rem; }
.weightrow .top { display: flex; justify-content: space-between; margin-bottom: 0.2rem; }
.weighttrack { background: #0F1633; border-radius: 5px; width: 100%; }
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


def restart():
    st.session_state.step = 0
    st.session_state.family_fips = None
    st.session_state.answers = []
    st.session_state.scanned = False


counties = load_counties()
if "step" not in st.session_state:
    restart()

# ---------- header ----------
st.markdown('<div class="tag">XENO-RELOCATION OFFICE · EARTH DIVISION</div>', unsafe_allow_html=True)
st.title("Where should a finance graduate live?")

questions = quiz_questions() if st.session_state.step > 0 else QUESTIONS
total_steps = len(questions) + 1  # family question plus the trade-off questions
step = st.session_state.step

# ---------- step 0: where is the family ----------
if step == 0:
    st.markdown(
        """
<div class="transmission"><span class="ufo">🛸</span>
<b>INCOMING TRANSMISSION.</b> Greetings, traveler. You have landed in the United States with a
finance degree and no idea where to park your saucer. Answer our probe's questions, and our
scanners will find the Earth county that fits you best. There are no wrong answers.
</div>
""",
        unsafe_allow_html=True,
    )
    st.write("")
    st.progress(0.0)
    st.markdown(f'<div class="probe-count">PROBE 1 OF UP TO {len(QUESTIONS) + 1}</div>', unsafe_allow_html=True)
    st.markdown('<div class="question">First, the home signal. Where does your Earth family live?</div>',
                unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    states = sorted(counties["state"].unique())
    state = c1.selectbox("Family's state", states, index=None, placeholder="Pick a state")
    in_state = counties[counties["state"] == state].sort_values("county") if state else counties.iloc[0:0]
    county_name = c2.selectbox("Family's county", in_state["county"].tolist(), index=None,
                               placeholder="Pick a county", disabled=state is None)
    b1, b2 = st.columns(2)
    if b1.button("📡  Lock on to this home signal", disabled=county_name is None):
        st.session_state.family_fips = in_state.loc[in_state["county"] == county_name, "fips"].iloc[0]
        st.session_state.step = 1
        st.rerun()
    if b2.button("🌌  I have no family on this planet"):
        st.session_state.family_fips = None
        st.session_state.step = 1
        st.rerun()

# ---------- steps 1..n: the trade-off questions ----------
elif step <= len(questions):
    item = questions[step - 1]
    st.progress(step / total_steps)
    st.markdown(f'<div class="probe-count">PROBE {step + 1} OF {total_steps}</div>', unsafe_allow_html=True)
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
        bar = st.progress(0.0, text="Scanning 3,222 Earth counties...")
        for i in range(1, 21):
            time.sleep(0.05)
            bar.progress(i / 20, text="Scanning 3,222 Earth counties...")
        bar.empty()
        st.session_state.scanned = True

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
    if family_fips:
        home = data.loc[data["fips"] == family_fips].iloc[0]
        data["family_miles"] = miles_between(home["lat"], home["lon"], data["lat"], data["lon"])
    else:
        data["family_miles"] = np.nan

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
        if family_fips:
            st.caption(f"Home signal: {home['county']}, {home['state']}.")
        st.write("")
        if st.button("🔄  Retake the probe"):
            restart()
            st.rerun()

    with right:
        st.subheader("Scan results: your top 10 counties")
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
            f"factor in your weights (most often rent, which Zillow reports for only 1,358 counties).</div>",
            unsafe_allow_html=True,
        )
        st.write("")

        show = pool.head(10).copy()
        show["place"] = show["county"] + ", " + show["state"]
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
        st.caption(
            "Fit score = weighted average of the county's percentile scores. On each factor the best "
            "county scores 100. Sources: Zillow rent, September 2026; USDA ERS employment, 2018 to 2023; "
            "County Health Rankings, 2025; Census county gazetteer, 2025."
        )
