"""Turn the Census 2025 county boundary file into a small GeoJSON map for the website.

Reads data_raw/cb_2025_us_county_20m_2026-12-11.zip (never changes it) and writes
data/counties_geo.json: one feature per county, id = 5-character county code (text),
coordinates rounded to 3 decimals (about 100 meters) to keep the file small.
"""
import json
import os

import shapefile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data_raw", "cb_2025_us_county_20m_2026-12-11.zip")
OUT = os.path.join(ROOT, "data", "counties_geo.json")


def rounded(coords):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], 3), round(coords[1], 3)]
    return [rounded(c) for c in coords]


def main():
    features = []
    with shapefile.Reader(SRC) as r:
        for sr in r.iterShapeRecords():
            rec = sr.record.as_dict()
            geom = sr.shape.__geo_interface__
            features.append({
                "type": "Feature",
                "id": rec["GEOID"],
                "properties": {"name": rec["NAMELSAD"], "state": rec["STUSPS"]},
                "geometry": {"type": geom["type"], "coordinates": rounded(geom["coordinates"])},
            })
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": features}, f, separators=(",", ":"))
    print("wrote", OUT, len(features), "counties,", os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
