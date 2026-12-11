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
  lat, lon         gazetteer center point, for distance to family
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


def main():
    table = gazetteer()
    for name, part in [("rent", rent()), ("jobs", jobs()), ("education", education())]:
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
