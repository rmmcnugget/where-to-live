"""Build the two files the comparison tab uses. Reads raw files in data_raw/ (never changes them).

data/weather_monthly.csv  one row per county: fips (text) and the average temperature (deg F) of
                          each calendar month over 2015 to 2024, from NOAA nClimDiv county data.
data/rent_history.csv     one row per county: fips (text) and Zillow's typical monthly rent for every
                          month in the Zillow file (2015 onward), rounded to whole dollars.

NOAA numbers the states alphabetically in its own order (Arkansas = 03), not in Census FIPS order
(Arkansas = 05), so each NOAA state code is translated to the Census code before the county code
is built.
"""
import os

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data_raw")
NOAA = "climdiv-tmpccy-v1.0.0-20261207_2026-12-11.txt"
ZILLOW = "zillow_zori_county_2026-11-12.csv"
TABLE = os.path.join(ROOT, "data", "county_table.csv")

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
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def weather(table):
    # postal code -> Census state code, taken from our own county table
    census = table.assign(st=table["fips"].str[:2]).groupby("state")["st"].first().to_dict()
    widths = [11] + [7] * 12
    w = pd.read_fwf(os.path.join(RAW, NOAA), widths=widths, header=None, dtype=str,
                    names=["key"] + MONTHS, encoding="latin-1")
    w["noaa_state"], w["county"], w["year"] = w["key"].str[:2], w["key"].str[2:5], w["key"].str[7:11].astype(int)
    w = w[(w["year"] >= 2015) & (w["year"] <= 2024)].copy()
    w["fips"] = w["noaa_state"].map(NOAA_STATES).map(census) + w["county"]
    for m in MONTHS:
        w[m] = pd.to_numeric(w[m]).where(lambda v: v > -99)
    out = w.dropna(subset=["fips"]).groupby("fips")[MONTHS].mean().round(1).reset_index()
    years = w.groupby("fips")["year"].nunique()
    print(f"weather: {len(out)} counties; years per county min {years.min()} max {years.max()}")
    return out


def rent_history():
    z = pd.read_csv(os.path.join(RAW, ZILLOW), dtype=str)
    months = [c for c in z.columns if c[:2] == "20"]
    fips = pd.DataFrame({"fips": z["StateCodeFIPS"].str.zfill(2) + z["MunicipalCodeFIPS"].str.zfill(3)})
    out = pd.concat([fips, z[months].apply(pd.to_numeric).round(0)], axis=1)
    print(f"rent history: {len(out)} counties, months {months[0]} to {months[-1]}")
    return out


def main():
    table = pd.read_csv(TABLE, dtype={"fips": str})
    for name, df in [("weather_monthly", weather(table)), ("rent_history", rent_history())]:
        assert df["fips"].is_unique and (df["fips"].str.len() == 5).all()
        matched = df["fips"].isin(table["fips"]).sum()
        extra = sorted(set(df["fips"]) - set(table["fips"]))
        print(f"  {name}: {matched} of {len(table)} table counties have a row; "
              f"{len(extra)} rows not in the table {extra[:8]}")
        df[df["fips"].isin(table["fips"])].to_csv(os.path.join(ROOT, "data", f"{name}.csv"), index=False)


if __name__ == "__main__":
    main()
