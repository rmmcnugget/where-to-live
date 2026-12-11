"""Build the county table for the capstone website.

Reads raw files in data_raw/ (never changes them) and writes
data/county_table.csv, one row per county, keyed by the 5-character
county code (fips, text, leading zeros kept).

Base list of counties: Census 2025 county gazetteer (3,222 counties).
Factors joined onto it by county code:
  rent_sep2026     Zillow typical monthly rent (ZORI), September 2026, dollars
  job_growth_pct   USDA ERS, change in employed residents 2018 to 2023, percent
  some_college_pct County Health Rankings 2025, adults 25-44 with some
                   education after high school, percent
  temp_jan ... temp_dec
                   NOAA nClimDiv county average temperature of each calendar month,
                   averaged over 2015 to 2024, degrees F (the site counts the months
                   inside each visitor's comfortable range)
  lat, lon         gazetteer center point, for distance to family

NOAA numbers the states alphabetically in its own order (Arkansas = 03), not in Census
order (Arkansas = 05), so each NOAA state code is translated to the Census code before
the county code is built.
"""
import os

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data_raw")
OUT = os.path.join(ROOT, "data", "county_table.csv")

GAZ = "2025_Gaz_counties_national_2026-12-11.zip"
ZILLOW = "zillow_zori_county_2026-11-12.csv"
USDA = "Unemployment2023_2026-11-12.xlsx"
CHR = "analytic_data2025_v3_2026-12-11.csv"
NOAA = "climdiv-tmpccy-v1.0.0-20261207_2026-12-11.txt"
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
# NOAA state code -> postal code, from NOAA's county-readme.txt state code table.
NOAA_STATES = {
    "01": "AL", "02": "AZ", "03": "AR", "04": "CA", "05": "CO", "06": "CT", "07": "DE", "08": "FL",
    "09": "GA", "10": "ID", "11": "IL", "12": "IN", "13": "IA", "14": "KS", "15": "KY", "16": "LA",
    "17": "ME", "18": "MD", "19": "MA", "20": "MI", "21": "MN", "22": "MS", "23": "MO", "24": "MT",
    "25": "NE", "26": "NV", "27": "NH", "28": "NJ", "29": "NM", "30": "NY", "31": "NC", "32": "ND",
    "33": "OH", "34": "OK", "35": "OR", "36": "PA", "37": "RI", "38": "SC", "39": "SD", "40": "TN",
    "41": "TX", "42": "UT", "43": "VT", "44": "VA", "45": "WA", "46": "WV", "47": "WI", "48": "WY",
    "49": "HI", "50": "AK",
}


def gazetteer():
    g = pd.read_csv(os.path.join(RAW, GAZ), sep="|", dtype=str, encoding="latin-1")
    g.columns = g.columns.str.strip()
    g = g.apply(lambda c: c.str.strip())
    return pd.DataFrame({
        "fips": g["GEOID"],
        "state": g["USPS"],
        "county": g["NAME"],
        "lat": g["INTPTLAT"].astype(float),
        "lon": g["INTPTLONG"].astype(float),
    })


def rent():
    z = pd.read_csv(os.path.join(RAW, ZILLOW), dtype=str)
    fips = z["StateCodeFIPS"].str.zfill(2) + z["MunicipalCodeFIPS"].str.zfill(3)
    return pd.DataFrame({"fips": fips, "rent_sep2026": pd.to_numeric(z["2026-09-30"])})


def jobs():
    u = pd.read_excel(os.path.join(RAW, USDA), header=4, dtype={"FIPS_Code": str})
    u = u[~u["FIPS_Code"].str.endswith("000")]  # drop the US and state total rows
    e18 = pd.to_numeric(u["Employed_2018"], errors="coerce")
    e23 = pd.to_numeric(u["Employed_2023"], errors="coerce")
    return pd.DataFrame({"fips": u["FIPS_Code"], "job_growth_pct": (e23 / e18 - 1) * 100})


def education():
    c = pd.read_csv(os.path.join(RAW, CHR), dtype=str, encoding="latin-1", low_memory=False)
    c = c.iloc[1:]  # second line holds short column codes, not a county
    c = c[c["County FIPS Code"] != "000"]  # drop the US and state total rows
    return pd.DataFrame({
        "fips": c["5-digit FIPS Code"],
        "some_college_pct": pd.to_numeric(c["Some College raw value"]) * 100,
    })


def weather(base):
    """Average temperature of each month over 2015 to 2024, one row per county."""
    census = base.assign(st=base["fips"].str[:2]).groupby("state")["st"].first().to_dict()
    w = pd.read_fwf(os.path.join(RAW, NOAA), widths=[11] + [7] * 12, header=None, dtype=str,
                    names=["key"] + MONTHS, encoding="latin-1")
    w["year"] = w["key"].str[7:11].astype(int)
    w = w[(w["year"] >= 2015) & (w["year"] <= 2024)].copy()
    # NOAA state code -> postal code -> Census state code, then add NOAA's 3-digit county code
    w["fips"] = w["key"].str[:2].map(NOAA_STATES).map(census) + w["key"].str[2:5]
    for m in MONTHS:
        w[m] = pd.to_numeric(w[m]).where(lambda v: v > -99)  # -99.90 marks a missing month
    out = w.dropna(subset=["fips"]).groupby("fips")[MONTHS].mean().round(1)
    return out.add_prefix("temp_").reset_index()


def main():
    table = gazetteer()
    for name, part in [("rent", rent()), ("jobs", jobs()), ("education", education()), ("weather", weather(table))]:
        assert part["fips"].is_unique, f"{name}: repeated county codes"
        assert (part["fips"].str.len() == 5).all(), f"{name}: county code not 5 characters"
        unmatched = sorted(set(part["fips"]) - set(table["fips"]))
        table = table.merge(part, on="fips", how="left", validate="one_to_one")
        col = part.columns[1]
        print(f"{name}: {table[col].notna().sum()} of {len(table)} counties got a value; "
              f"{len(unmatched)} source codes not in gazetteer {unmatched[:10]}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    table.to_csv(OUT, index=False)
    print("wrote", OUT, table.shape)


if __name__ == "__main__":
    main()
