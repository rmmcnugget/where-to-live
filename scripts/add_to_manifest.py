"""Append rows to data_raw/manifest.csv. Reads raw files, never changes them.

Usage: python add_to_manifest.py <pulls.tsv>
pulls.tsv has tab-separated lines: file name, URL, pull time (UTC).

Row count = data rows, not counting the header line.
  CSV:  records parsed by the csv module, minus the header.
  ZIP:  lines of the single text file inside, minus the header;
        for a shapefile zip, the number of shapes (one per county).
  NOAA climdiv files (fixed width, no header): every non-blank line.
  XLSX: rows of the first sheet below its header row that have two or
        more filled cells (title and footnote lines fill only one cell).
"""
import csv
import hashlib
import os
import sys
import zipfile

import openpyxl

RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data_raw")
MANIFEST = os.path.join(RAW, "manifest.csv")
FIELDS = ["file_name", "url", "pulled_at_utc", "size_bytes", "sha256", "row_count"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def csv_rows(path):
    with open(path, newline="", encoding="latin-1") as f:
        return sum(1 for _ in csv.reader(f)) - 1


def zip_rows(path):
    with zipfile.ZipFile(path) as z:
        if any(n.endswith(".shp") for n in z.namelist()):  # a map file: count its shapes
            import shapefile
            with shapefile.Reader(path) as r:
                return len(r)
        (inner,) = z.namelist()
        with z.open(inner) as f:
            return sum(1 for line in f if line.strip()) - 1


def xlsx_rows(path):
    ws = openpyxl.load_workbook(path, read_only=True).worksheets[0]
    filled = [sum(v not in (None, "") for v in r) for r in ws.iter_rows(values_only=True)]
    header = next(i for i, n in enumerate(filled) if n >= 2)
    return sum(1 for n in filled[header + 1:] if n >= 2)


def main(pulls):
    existing = set()
    if os.path.exists(MANIFEST):
        with open(MANIFEST, newline="", encoding="utf-8") as f:
            existing = {r["file_name"] for r in csv.DictReader(f)}
    new = not os.path.exists(MANIFEST)
    with open(pulls, encoding="utf-8") as f, open(MANIFEST, "a", newline="", encoding="utf-8") as out:
        w = csv.DictWriter(out, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for line in f:
            name, url, when = line.rstrip("\n").split("\t")
            if name in existing:
                print("already in manifest:", name)
                continue
            path = os.path.join(RAW, name)
            low = name.lower()
            if low.startswith("climdiv-"):  # NOAA fixed-width file, no header line
                with open(path, encoding="latin-1") as raw:
                    rows = sum(1 for ln in raw if ln.strip())
            else:
                rows = xlsx_rows(path) if low.endswith(".xlsx") else zip_rows(path) if low.endswith(".zip") else csv_rows(path)
            row = dict(file_name=name, url=url, pulled_at_utc=when,
                       size_bytes=os.path.getsize(path), sha256=sha256(path), row_count=rows)
            w.writerow(row)
            print(row)


if __name__ == "__main__":
    main(sys.argv[1])
