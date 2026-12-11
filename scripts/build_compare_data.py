"""Build data/rent_history.csv for the comparison tab. Reads raw files in data_raw/ (never changes them).

data/rent_history.csv  one row per county: fips (text) and Zillow's typical monthly rent for every
                       month in the Zillow file (2015 onward), rounded to whole dollars.

(Monthly temperatures are columns of data/county_table.csv, built by build_county_table.py.)
"""
import os

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data_raw")
ZILLOW = "zillow_zori_county_2026-11-12.csv"
TABLE = os.path.join(ROOT, "data", "county_table.csv")

def rent_history():
    z = pd.read_csv(os.path.join(RAW, ZILLOW), dtype=str)
    months = [c for c in z.columns if c[:2] == "20"]
    fips = pd.DataFrame({"fips": z["StateCodeFIPS"].str.zfill(2) + z["MunicipalCodeFIPS"].str.zfill(3)})
    out = pd.concat([fips, z[months].apply(pd.to_numeric).round(0)], axis=1)
    print(f"rent history: {len(out)} counties, months {months[0]} to {months[-1]}")
    return out


def main():
    table = pd.read_csv(TABLE, dtype={"fips": str})
    for name, df in [("rent_history", rent_history())]:
        assert df["fips"].is_unique and (df["fips"].str.len() == 5).all()
        matched = df["fips"].isin(table["fips"]).sum()
        extra = sorted(set(df["fips"]) - set(table["fips"]))
        print(f"  {name}: {matched} of {len(table)} table counties have a row; "
              f"{len(extra)} rows not in the table {extra[:8]}")
        df[df["fips"].isin(table["fips"])].to_csv(os.path.join(ROOT, "data", f"{name}.csv"), index=False)


if __name__ == "__main__":
    main()
