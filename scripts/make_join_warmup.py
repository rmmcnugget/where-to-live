"""Write output/join_warmup.xlsx with two sheets of Arkansas rows. Nothing in data_raw is changed.

counties: Census 2024 county gazetteer -> GEOID, NAME, ALAND_SQMI (GEOID as text).
rents:    Zillow ZORI county file -> RegionName, StateCodeFIPS, MunicipalCodeFIPS,
          and the last month's column. The two code columns are written exactly as
          the file has them (text, leading zeros kept).
"""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook

GAZ = "data_raw/2024_Gaz_counties_national.zip"
ZORI = "data_raw/zillow_zori_county.csv"
OUT = Path("output/join_warmup.xlsx")

# Gazetteer: tab-separated; the last header has trailing spaces, so strip names.
gaz = pd.read_csv(GAZ, sep="\t", dtype=str, keep_default_na=False)
gaz.columns = gaz.columns.str.strip()
counties = gaz.loc[gaz["USPS"] == "AR", ["GEOID", "NAME", "ALAND_SQMI"]].reset_index(drop=True)
counties["ALAND_SQMI"] = counties["ALAND_SQMI"].astype(float)

zori = pd.read_csv(ZORI, dtype=str, keep_default_na=False)  # exact text of each cell
last_month = zori.columns[-1]
rents = zori.loc[zori["State"] == "AR",
                 ["RegionName", "StateCodeFIPS", "MunicipalCodeFIPS", last_month]].reset_index(drop=True)
rents[last_month] = rents[last_month].astype(float)

TEXT_COLS = {"GEOID", "NAME", "RegionName", "StateCodeFIPS", "MunicipalCodeFIPS"}

wb = Workbook()
wb.remove(wb.active)
for title, df in [("counties", counties), ("rents", rents)]:
    ws = wb.create_sheet(title)
    ws.append(list(df.columns))
    for row in df.itertuples(index=False):
        ws.append(list(row))
    # Text columns: mark as text format so Excel does not drop leading zeros.
    for j, c in enumerate(df.columns, start=1):
        if c in TEXT_COLS:
            for (cell,) in ws.iter_rows(min_col=j, max_col=j, min_row=2):
                cell.number_format = "@"

OUT.parent.mkdir(exist_ok=True)
wb.save(OUT)
print(f"counties: {len(counties)} rows | rents: {len(rents)} rows (last month {last_month}) -> {OUT}")
