#!/usr/bin/env python3
"""IMRS/HSE Atlas (2026) context panels, pp. 28 and 52-54.

Transcribed as printed (see docs/IMRS_CONTEXT.md):
- p. 53 preliminary 2026 census (>39m) and IMRS forecast (50m by 2050),
  shown beside this site's own projection, never replacing it;
- p. 28 expected average annual flood deaths/losses/affected by region
  (Country Risk Profile: Uzbekistan, CAREC 2022, via the Atlas);
- p. 52 urban population share by region, with the Atlas's internal
  inconsistency (regional shares imply 50.1% nationally, 45.6%
  excluding Tashkent city, vs 54.5% in the p. 53 text) stated, not
  smoothed over.
Regional forecast endpoints on p. 54 are chart-only approximations in
the source notes, so no regional forecast numbers are published here.
Generates data/imrs_context.json + .csv and embeds a compact copy in
index.html between /*IMRSCTX_START*/ ... /*IMRSCTX_END*/ so the UI
works before the Pages workflow copy list carries the data files
(pending-deploy in the manifest, like imrs_rating).
Run from repo root: python3 scripts/build_imrs_context.py
"""
import csv
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# region_code, book region (en), deaths/yr, losses $m/yr, affected/yr,
# urban share % (p. 52). Flood order as printed on p. 28 (ascending
# losses); urban order is sorted in the UI.
ROWS = [
    ("1726", "Tashkent city", 1, 2.5, 1357, 100.0),
    ("1727", "Tashkent region", 15, 5.8, 14997, 50.0),
    ("1708", "Jizzakh", 5, 5.1, 5061, 47.0),
    ("1712", "Navoi", 9, 9.1, 8893, 49.3),
    ("1730", "Fergana", 7, 16.4, 7365, 56.8),
    ("1724", "Syrdarya", 11, 18.5, 11053, 43.0),
    ("1722", "Surkhandarya", 8, 20.3, 8375, 36.1),
    ("1710", "Kashkadarya", 14, 20.5, 13540, 42.7),
    ("1718", "Samarkand", 19, 31.6, 18983, 36.5),
    ("1706", "Bukhara", 23, 40.0, 22919, 36.9),
    ("1714", "Namangan", 17, 47.2, 17369, 54.4),
    ("1733", "Khorezm", 31, 55.7, 30976, 33.0),
    ("1703", "Andijan", 27, 60.7, 26947, 52.2),
    ("1735", "Karakalpakstan", 32, 65.2, 32224, 48.8),
]

POPULATION = {
    "census_2026_preliminary": ">39 million (preliminary 2026 census "
                               "results, Atlas p. 53; no district "
                               "breakdown published there)",
    "imrs_forecast": "50 million no later than 2050 (IMRS forecast "
                     "cited Atlas pp. 53-54; regional chart endpoints "
                     "are approximate readings only and are not "
                     "published here as data)",
    "site_base_2026": 39023600,
    "site_projection_2030_central": 42134000,
    "site_projection_2035_central": 46381300,
    "site_method": "Exponential extrapolation of 2016-2026 growth "
                   "shrunk toward regional/national growth; not a "
                   "cohort-component model (docs/PROJECTIONS.md). "
                   "Shown beside the census/IMRS figures, not "
                   "replaced by them.",
}


def build():
    regions = [{
        "region_code": code, "region_en": name,
        "flood_deaths_per_year": deaths,
        "flood_losses_usd_m_per_year": losses,
        "flood_affected_per_year": affected,
        "urban_share_pct": urban,
    } for code, name, deaths, losses, affected, urban in ROWS]
    assert len(regions) == 14
    totals = {
        "flood_deaths_per_year": sum(r["flood_deaths_per_year"] for r in regions),
        "flood_losses_usd_m_per_year": round(
            sum(r["flood_losses_usd_m_per_year"] for r in regions), 1),
        "flood_affected_per_year": sum(r["flood_affected_per_year"] for r in regions),
    }
    # Printed checks: deaths sum to the p. 27 figure of 219/yr.
    assert totals["flood_deaths_per_year"] == 219, totals
    assert totals["flood_losses_usd_m_per_year"] == 398.6, totals
    return {
        "source": "IMRS/HSE Atlas: Impact of changing water-climate "
                  "conditions on the economic development of "
                  "Uzbekistan (2026), pp. 28, 52-54",
        "flood_source": "Country Risk Profile: Uzbekistan (CAREC "
                        "Program, Manila, 2022), via Atlas p. 28; "
                        "expected average annual impact, modelled, "
                        "not observed counts for a single year",
        "spatial_support": "regional_context (flood, urban) and "
                           "national_context (census/forecast); "
                           "never district values, never used to "
                           "rank districts",
        "caveats": [
            "Urban shares are as printed on Atlas p. 52 (year not "
            "stated there). Their population-weighted mean is 50.1% "
            "(45.6% excluding Tashkent city), against 54.5% "
            "urbanisation in the Atlas p. 53 "
            "text: an internal inconsistency in the book (or a "
            "different year/definition), stated on the site and to "
            "be verified against SIAT before citing either figure.",
            "Flood losses here (about $398.6m/yr average annual) "
            "use the Country Risk Profile framing; do not conflate "
            "with the Atlas p. 27 'ordinary floods about 1% of GDP' "
            "framing, a different return-period basis.",
            "The preliminary census figure has no district "
            "breakdown in the Atlas, so this site's district panel "
            "and projection base are not replaced by it.",
        ],
        "population": POPULATION,
        "totals": totals,
        "regions": regions,
    }


def main():
    data = build()
    (ROOT / "data/imrs_context.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["region_code", "region_en", "flood_deaths_per_year",
                "flood_losses_usd_m_per_year", "flood_affected_per_year",
                "urban_share_pct"])
    for r in data["regions"]:
        w.writerow([r["region_code"], r["region_en"],
                    r["flood_deaths_per_year"],
                    r["flood_losses_usd_m_per_year"],
                    r["flood_affected_per_year"], r["urban_share_pct"]])
    (ROOT / "data/imrs_context.csv").write_text(buf.getvalue(), encoding="utf-8")
    compact = {
        "pop": [data["population"]["site_base_2026"],
                data["population"]["site_projection_2030_central"],
                data["population"]["site_projection_2035_central"]],
        "totals": [data["totals"]["flood_deaths_per_year"],
                   data["totals"]["flood_losses_usd_m_per_year"],
                   data["totals"]["flood_affected_per_year"]],
        "regions": [[r["region_code"], r["flood_deaths_per_year"],
                     r["flood_losses_usd_m_per_year"],
                     r["flood_affected_per_year"], r["urban_share_pct"]]
                    for r in data["regions"]],
    }
    idx = ROOT / "index.html"
    html = idx.read_text(encoding="utf-8")
    start, end = "/*IMRSCTX_START*/", "/*IMRSCTX_END*/"
    assert start in html and end in html, "IMRSCTX markers missing in index.html"
    pre, rest = html.split(start, 1)
    _, post = rest.split(end, 1)
    html = (pre + start + "const IMRS_CONTEXT="
            + json.dumps(compact, separators=(",", ":")) + ";" + end + post)
    idx.write_text(html, encoding="utf-8")
    print(f"imrs_context: 14 regions, totals {data['totals']}")


if __name__ == "__main__":
    main()
