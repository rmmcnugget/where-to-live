"""Write output/hunt_sample.xlsx: 1,000 random rows (seed 9) of the raw loan file.

Values are written as they appear in the file. A column the file stores as
numbers is written as numbers; a column that holds any word (such as Exempt)
is written as text, so Excel shows it the way the file really is.
Identifier columns are always text. Nothing in data_raw is changed.
"""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook

SRC = "data_raw/hmda_lar_nwa_2020_2024.csv.gz"
OUT = Path("output/hunt_sample.xlsx")
ID_COLS = ["lei", "state_code", "county_code", "census_tract", "derived_msa-md"]
COLS = ["activity_year", "county_code", "census_tract", "action_taken",
        "loan_purpose", "occupancy_type", "loan_amount", "property_value",
        "interest_rate", "income", "debt_to_income_ratio", "applicant_age",
        "co-applicant_age"]

typed = pd.read_csv(SRC, dtype={c: str for c in ID_COLS}, low_memory=False)
raw = pd.read_csv(SRC, dtype=str, keep_default_na=False)  # exact text of each cell

sample_idx = typed.sample(n=1000, random_state=9).index.sort_values()
numeric = {c for c in COLS if c not in ID_COLS and pd.api.types.is_numeric_dtype(typed[c])}

wb = Workbook()
ws = wb.active
ws.title = "raw_sample"
ws.append(["row_number"] + COLS)
for i in sample_idx:
    row = [int(i) + 1]  # position in the raw file, counting data rows from 1
    for c in COLS:
        text = raw.at[i, c]
        if text == "":
            row.append(None)
        elif c in numeric:
            v = float(text)
            row.append(int(v) if v.is_integer() else v)
        else:
            row.append(text)
    ws.append(row)

# Identifier and text columns: mark as text format so Excel does not convert them.
for j, c in enumerate(COLS, start=2):
    if c not in numeric:
        for cell in ws.iter_cols(min_col=j, max_col=j, min_row=2):
            for x in cell:
                x.number_format = "@"

OUT.parent.mkdir(exist_ok=True)
wb.save(OUT)
print(f"{ws.max_row - 1} rows, {ws.max_column} columns -> {OUT}")
print("written as numbers:", sorted(numeric))
print("written as text:", [c for c in COLS if c not in numeric])
