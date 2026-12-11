# Where should a finance alien live?

A Streamlit website for the FDA I capstone (FINN 43203). Zib Quorvax, a finance graduate from the
planet Krelloq-7, needs a US county to live in. The visitor answers a short quiz, and the site ranks
US counties by how well each one fits those answers.

## What the site does

- **Quiz (the input form):** multiple-choice trade-offs, a ranking of the factors, importance sliders
  and a comfortable-temperature range. The answers become each factor's weight, shown on the results page.
- **Ranking:** the top counties by fit score, with region, state and how-many filters, a state ranking,
  a medal podium and a CSV download.
- **Compare two counties:** side-by-side values, a who-wins chart, rent over time and monthly temperatures.
- **Map:** every county shaded by fit score.
- **How this works:** the data, each factor's source and date, how answers become weights, how the
  fit score is computed, and the caveats. Every number on that page is computed from the data.

## Factors

| Factor | Better when | Source and date |
|---|---|---|
| Rent | lower | Zillow Observed Rent Index, September 2026 |
| Job growth (employed residents, 2018 to 2023) | higher | USDA Economic Research Service, 2023 release |
| Education (adults 25 to 44 with some college) | higher | County Health Rankings & Roadmaps, 2025 |
| Comfortable weather (months inside the visitor's range) | more months | NOAA nClimDiv county temperatures, 2015 to 2024 |
| Distance to family | closer | Census Bureau county gazetteer, 2025 |

The fit score is the weighted average of each county's percentile scores (0 to 100, best county = 100).

## Files

- `app.py`: the website. `ui_fx.py`: the pixel animations and the sound, which is generated in the browser.
- `data/county_table.csv`: the county table (one row per county, county code kept as 5-character text).
- `data/rent_history.csv`: Zillow monthly rent for the comparison chart.
- `data/counties_geo.json`: county outlines for the maps (Census 2025 cartographic boundary file).
- `scripts/build_county_table.py`, `scripts/build_compare_data.py`, `scripts/build_county_map.py`: rebuild
  the files in `data/` from the raw downloads (kept out of the repository in `data_raw/`).

## Run it on your computer

```
pip install -r requirements.txt
streamlit run app.py
```
