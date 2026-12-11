"""Inspection checklist for the Census county population file. Reads data_raw, changes nothing."""
import sys
import pandas as pd

path = sys.argv[1] if len(sys.argv) > 1 else "data_raw/co-est2024-alldata.csv"

# Census files are often Latin-1 (e.g. "Doña Ana"); use UTF-8 when it decodes cleanly.
with open(path, "rb") as f:
    data = f.read()
try:
    data.decode("utf-8")
    enc = "utf-8"
except UnicodeDecodeError:
    enc = "latin-1"

# Identifier columns are text, so leading zeros survive.
ID_COLS = ["SUMLEV", "REGION", "DIVISION", "STATE", "COUNTY"]

df = pd.read_csv(path, dtype={c: str for c in ID_COLS}, encoding=enc, low_memory=False)
raw = pd.read_csv(path, dtype=str, keep_default_na=False, encoding=enc)  # values exactly as written

pd.set_option("display.width", 200, "display.max_rows", 200, "display.max_columns", 20)

print(f"file encoding: {enc}")

print("\n== 1. Shape ==")
print(f"{len(df):,} rows, {df.shape[1]} columns")

print("\n== 2. What one row is ==")
print("SUMLEV", df["SUMLEV"].value_counts().sort_index().to_dict(), "(040 = state total, 050 = county)")
print("distinct STATE:", df["STATE"].nunique())
fips = df["STATE"] + df["COUNTY"]
print("distinct STATE+COUNTY:", fips.nunique(), "| repeated:", fips.duplicated().sum())

print("\n== 3. First rows (selected columns) ==")
print(raw[["SUMLEV", "STATE", "COUNTY", "STNAME", "CTYNAME",
           "ESTIMATESBASE2020", "POPESTIMATE2020", "POPESTIMATE2024"]].head())

print("\n== 4. Column types ==")
types = pd.DataFrame({"dtype": df.dtypes.astype(str), "example": raw.iloc[0]})
types["kind"] = ["number" if pd.api.types.is_numeric_dtype(df[c]) else "text" for c in df.columns]
print(types.to_string())
for c in ["STATE", "COUNTY"]:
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
