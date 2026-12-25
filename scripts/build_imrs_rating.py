#!/usr/bin/env python3
"""IMRS/HSE Atlas (2026) adaptation rating, p. 74 top-25% table.

Transcribed exactly as printed (see docs/IMRS_RATING.md). Generates
data/imrs_rating.json + data/imrs_rating.csv and embeds the same table
into index.html between /*IMRS_START*/ ... /*IMRS_END*/ so the profile
UI works even before the Pages workflow copy list carries the data
files (they are listed as pending-deploy in the data manifest).
Run from repo root: python3 scripts/build_imrs_rating.py
"""
import csv
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# top_max: highest rank still in the top 25%. Dust is capped at 33:
# only 33 units have non-zero dust risk, so the tied rank-34 zero-risk
# group is not top-quartile (Atlas pp. 66-67, 74 footnote).
RISKS = [
    {"id": "precipitation_agriculture", "places": 166, "top_max": 41},
    {"id": "glacier_melt", "places": 142, "top_max": 35},
    {"id": "dust_storms", "places": 195, "top_max": 33},
    {"id": "floods", "places": 195, "top_max": 48},
    {"id": "heat_waves", "places": 195, "top_max": 48},
]
SCENARIOS = ["SSP1-2.6", "SSP2-4.5", "SSP5-8.5"]

# region_code, book region (en), book unit (en), matched SOATO codes on
# this site, match note, ranks per risk (SSP1-2.6/SSP2-4.5/SSP5-8.5,
# None = "–" not calculated). Order as printed on p. 74.
# Qarshi is the district (the Atlas text pp. 68-71 discusses Qarshi
# district), not Qarshi city. Tashkent is one city-wide Atlas unit; this
# site has 12 Tashkent city districts (region 1726), so it is matched
# to the region, never to a single city district.
ROWS = [
    ("1710", "Kashkadarya", "Qarshi", ["1710224"], "district (not Qarshi city)",
     [[22, 32, 43], [34, 34, 34], [25, 26, 26], [3, 1, 14], [44, 11, 8]]),
    ("1710", "Kashkadarya", "G'uzor", ["1710207"], "district",
     [[8, 10, 14], [4, 4, 4], [5, 3, 6], [69, 51, 76], [49, 13, 13]]),
    ("1710", "Kashkadarya", "Qamashi", ["1710220"], "district",
     [[5, 5, 9], [36, 36, 36], [20, 19, 21], [54, 36, 56], [8, 5, 5]]),
    ("1722", "Surkhandarya", "Denov", ["1722210"],
     "district; Atlas unit also includes Denov city",
     [[24, 55, 60], [51, 51, 51], [1, 1, 1], [37, 56, 61], [3, 2, 2]]),
    ("1710", "Kashkadarya", "Ko'kdala", ["1710240"], "district",
     [[10, 15, 25], [136, 136, 136], [11, 11, 11], [18, 7, 20], [73, 33, 35]]),
    ("1710", "Kashkadarya", "Koson", ["1710229"], "district",
     [[1, 1, 1], [55, 55, 55], [17, 18, 18], [86, 72, 96], [19, 7, 7]]),
    ("1710", "Kashkadarya", "Mirishkor", ["1710233"], "district",
     [[9, 9, 8], [100, 100, 100], [23, 23, 23], [5, 19, 33], [98, 78, 73]]),
    ("1722", "Surkhandarya", "Sariosiyo", ["1722217"], "district",
     [[98, 133, 128], [90, 90, 90], [7, 7, 7], [17, 24, 31], [32, 21, 21]]),
    ("1722", "Surkhandarya", "Sho'rchi", ["1722226"], "district",
     [[81, 110, 110], [96, 96, 96], [4, 5, 4], [41, 66, 70], [22, 18, 20]]),
    ("1722", "Surkhandarya", "Uzun", ["1722221"], "district",
     [[74, 113, 108], [109, 109, 109], [3, 6, 5], [15, 28, 35], [51, 38, 44]]),
    ("1710", "Kashkadarya", "Kitob", ["1710232"], "district",
     [[12, 19, 28], [45, 44, 45], [34, 34, 34], [45, 25, 43], [39, 16, 15]]),
    ("1722", "Surkhandarya", "Sherobod", ["1722223"], "district",
     [[16, 11, 30], [141, 141, 141], [15, 15, 15], [99, 116, 124], [30, 15, 19]]),
    ("1726", "Tashkent city", "Tashkent", [],
     "city-wide Atlas unit; shown on all 12 Tashkent city district profiles (region 1726)",
     [None, [2, 2, 2], [34, 34, 34], [2, 3, 1], [1, 1, 1]]),
    ("1703", "Andijan", "Andijon district", ["1703203"], "district (not Andijan city)",
     [[119, 112, 121], [22, 22, 21], [34, 34, 34], [20, 16, 10], [17, 23, 23]]),
    ("1730", "Fergana", "Qo'shtepa", ["1730206"], "district",
     [[102, 87, 98], [26, 26, 26], [34, 34, 34], [32, 29, 25], [40, 48, 48]]),
    ("1722", "Surkhandarya", "Muzrabot", ["1722207"], "district",
     [[14, 8, 16], [140, 140, 140], [13, 13, 13], [147, 149, 149], [75, 44, 60]]),
    ("1718", "Samarkand", "Ishtixon", ["1718212"], "district",
     [[27, 48, 72], [116, 116, 116], [34, 34, 34], [21, 23, 30], [69, 26, 27]]),
    ("1703", "Andijan", "Baliqchi", ["1703206"], "district",
     [[132, 114, 117], [30, 30, 30], [34, 34, 34], [55, 42, 42], [41, 60, 67]]),
    ("1714", "Namangan", "Pop", ["1714219"], "district",
     [[66, 38, 35], [108, 108, 108], [34, 34, 34], [28, 14, 7], [28, 92, 85]]),
    ("1730", "Fergana", "Fergana city", ["1730401"], "city (not Fergana district)",
     [[166, 166, 166], [32, 32, 32], [34, 34, 34], [19, 18, 16], [35, 29, 28]]),
    ("1730", "Fergana", "Rishton", ["1730224"], "district",
     [[57, 35, 54], [102, 102, 102], [34, 34, 34], [46, 50, 45], [48, 62, 52]]),
    ("1718", "Samarkand", "Payariq", ["1718224"], "district",
     [[6, 13, 29], None, [34, 34, 34], [35, 39, 49], [62, 39, 37]]),
]


def top25_count(ranks):
    """Risks in the top 25% in at least one scenario."""
    n = 0
    for risk, cell in zip(RISKS, ranks):
        if cell and any(r <= risk["top_max"] for r in cell):
            n += 1
    return n


def build():
    units = []
    for region_code, region_en, unit_en, codes, note, ranks in ROWS:
        units.append({
            "region_code": region_code,
            "region_en": region_en,
            "unit_en": unit_en,
            "soato_codes": codes,
            "match_note": note,
            "ranks": {r["id"]: cell for r, cell in zip(RISKS, ranks)},
            "top25_risks": top25_count(ranks),
        })
    assert len(units) == 22, len(units)
    assert all(u["top25_risks"] >= 3 for u in units), \
        [(u["unit_en"], u["top25_risks"]) for u in units]
    return {
        "source": "IMRS/HSE Atlas: Impact of changing water-climate conditions "
                  "on the economic development of Uzbekistan (2026), p. 74; "
                  "method pp. 7-10",
        "table_title_en": "Units in the top 25% for three or more risk types "
                          "in at least one scenario",
        "rank_meaning": "1 = greatest adaptation need; ranks are the Atlas "
                        "authors', transcribed as printed, not recomputed",
        "scenarios": SCENARIOS,
        "risks": RISKS,
        "atlas_units": 195,
        "site_districts": 206,
        "caveats": [
            "The Atlas ranks 195 cities/districts; this site covers 206 "
            "districts, so units do not always match. The Atlas merges "
            "Denov city into Denov district, Davlatobod and Yangi Namangan "
            "into Namangan city, and Uchquduq city into Uchquduq district; "
            "Tashkent is one city-wide unit.",
            "Only this top table is published: absence from it does not "
            "mean low risk.",
            "Each risk R = (H x E x V)^(1/3): hazard is projected climate "
            "change 2040-2059 vs 1981-2010 (five CMIP6 models); exposure "
            "and vulnerability use 2024 data and are largely "
            "socio-economic, so a high rank is not purely climatic.",
            "Places per rating: precipitation 166, glacier 142, dust 195 "
            "(non-zero risk in 33; rank 34 is the tied zero-risk group), "
            "floods 195, heat 195. Null = risk not calculated.",
        ],
        "units": units,
    }


def main():
    data = build()
    (ROOT / "data/imrs_rating.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    cols = ["region_code", "region_en", "unit_en", "soato_codes", "match_note",
            "top25_risks"]
    for r in RISKS:
        for s in SCENARIOS:
            cols.append(f"{r['id']}_{s}")
    w.writerow(cols)
    for u in data["units"]:
        row = [u["region_code"], u["region_en"], u["unit_en"],
               "+".join(u["soato_codes"]), u["match_note"], u["top25_risks"]]
        for r in RISKS:
            cell = u["ranks"][r["id"]]
            row += cell if cell else ["", "", ""]
        w.writerow(row)
    (ROOT / "data/imrs_rating.csv").write_text(buf.getvalue(), encoding="utf-8")
    # Embed a compact copy in index.html (UI must not depend on the
    # pending-deploy data files).
    compact = {"risks": [[r["id"], r["places"], r["top_max"]] for r in RISKS],
               "units": [[u["region_code"], u["soato_codes"], u["top25_risks"],
                          [u["ranks"][r["id"]] for r in RISKS]]
                         for u in data["units"]]}
    idx = ROOT / "index.html"
    html = idx.read_text(encoding="utf-8")
    start, end = "/*IMRS_START*/", "/*IMRS_END*/"
    assert start in html and end in html, "IMRS markers missing in index.html"
    pre, rest = html.split(start, 1)
    _, post = rest.split(end, 1)
    html = (pre + start + "const IMRS_RATING="
            + json.dumps(compact, separators=(",", ":")) + ";" + end + post)
    idx.write_text(html, encoding="utf-8")
    print(f"imrs_rating: {len(data['units'])} units, "
          f"top25 counts {[u['top25_risks'] for u in data['units']]}")


if __name__ == "__main__":
    main()
