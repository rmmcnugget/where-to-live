"""Inspection checklist for the HMDA loan file. Reads data_raw, changes nothing."""
import sys
import pandas as pd

path = sys.argv[1] if len(sys.argv) > 1 else "data_raw/hmda_lar_nwa_2020_2024.csv.gz"

# Identifier columns are text, so leading zeros survive.
ID_COLS = ["lei", "state_code", "county_code", "census_tract", "derived_msa-md"]

df = pd.read_csv(path, dtype={c: str for c in ID_COLS}, low_memory=False)
raw = pd.read_csv(path, dtype=str, keep_default_na=False)  # values exactly as written

pd.set_option("display.width", 200, "display.max_rows", 200, "display.max_columns", 20)

print("== 1. Shape ==")
print(f"{len(df):,} rows, {df.shape[1]} columns")

print("\n== 2. What one row is ==")
for c in ["activity_year", "action_taken", "loan_purpose"]:
    print(c, df[c].value_counts().sort_index().to_dict())
print("distinct lei:", df["lei"].nunique())

print("\n== 3. First rows (selected columns) ==")
print(raw[["activity_year", "lei", "county_code", "census_tract", "action_taken",
           "loan_amount", "interest_rate", "income", "applicant_age"]].head())

print("\n== 4. Column types ==")
types = pd.DataFrame({"dtype": df.dtypes.astype(str),
                      "example": raw.iloc[0]})
types["kind"] = ["number" if pd.api.types.is_numeric_dtype(df[c]) else "text" for c in df.columns]
print(types.to_string())
for c in ["county_code", "census_tract"]:
    print(c, "distinct lengths:", sorted(raw[c].str.len().unique().tolist()),
          "sample:", raw[c].unique()[:3].tolist())

print("\n== 5. Summary of numeric columns ==")
print(df.select_dtypes("number").describe().T.to_string())

print("\n== 6. Blanks per column ==")
blanks = (raw == "").sum()
blanks = blanks[blanks > 0].sort_values(ascending=False)
print(f"{len(blanks)} of {df.shape[1]} columns have blanks")
print(blanks.to_string())

print("\n== 7. Exact duplicate rows ==")
dup = raw.duplicated()
print(f"{dup.sum():,} rows repeat an earlier row")
