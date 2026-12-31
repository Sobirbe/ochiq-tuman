"""Build Phase 7.3 environmental-dashboard data and embed it in map.html.

The Pages workflow copies only named files, so data/environment_dashboard.json
does not deploy by itself. This script therefore writes the JSON and embeds
an identical copy in map.html between ENV_DASH markers; check_site.py
verifies the two copies match and that no context value leaks into the
district layer. Values are copied from the already-published Phase 7.0-7.2
files, never recomputed or spliced across sources.
"""
import csv
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
COMBINED = "1714401+1714212"

registry = json.loads((root / "data/indicator_registry.json").read_text(encoding="utf-8"))
# IMRS/HSE Atlas panels (rating, flood) are registered environment
# context but are not dashboard map series; they render as panels.
env = [i for i in registry["indicators"] if i["theme"] == "environment"
       and not i["indicator_id"].startswith("imrs_")]
names = json.loads((root / "data/district_names.json").read_text(encoding="utf-8"))
pm25 = json.loads((root / "data/pm25_district_2015_2024.json").read_text(encoding="utf-8"))
official = json.loads((root / "data/environment_official.json").read_text(encoding="utf-8"))
satellite = json.loads((root / "data/environment_satellite.json").read_text(encoding="utf-8"))

district_codes = [d["soato_code"] for d in names["districts"]]
region_codes = [r["code"] for r in names["regions"]]
groups = [c for c in district_codes if c not in COMBINED.split("+")] + [COMBINED]

# Official time series from the published CSV (latest-only JSON is not enough
# for trends); rounded to 3dp for page weight, checker allows that tolerance.
series = {}
with open(root / "data/environment_official.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        series.setdefault(row["indicator_id"], {}).setdefault(
            row["geography_code"], {})[int(row["year"])] = round(float(row["value"]), 3)


def aligned(by_code, codes):
    years = sorted({y for vals in by_code.values() for y in vals})
    return years, {c: [by_code.get(c, {}).get(y) for y in years] for c in codes}


indicators = []
for meta in env:
    iid, support = meta["indicator_id"], meta["spatial_support"]
    entry = {
        "id": iid,
        "labels": meta["labels"],
        "unit": meta["unit"],
        "spatial_support": support,
        "quality_flag": meta["quality_flag"],
        "polarity": meta["polarity"],
        "source": meta["source"],
        "source_urls": meta["source_urls"],
        "coverage": meta["coverage"],
    }
    if iid == "pm25_exposure_population_weighted":
        entry["years"] = pm25["years"]
        entry["values"] = {c: pm25["districts"].get(c) for c in groups}
        entry["period"] = "2015–2024"
    elif iid in official["indicators"]:
        codes = (district_codes if support == "district_measured"
                 else region_codes if support == "regional_context" else ["1700"])
        entry["years"], entry["values"] = aligned(series[iid], codes)
        entry["period"] = f"{entry['years'][0]}–{entry['years'][-1]}"
    elif iid in satellite["indicators"]:
        snap = satellite["indicators"][iid]
        entry["years"] = []
        entry["period"] = snap["period"]
        # Explicit nulls: missing (e.g. coverage-gated LST) stays visible.
        entry["values"] = {c: snap["districts"].get(c) for c in groups}
    else:  # current temperature / PM2.5: live point values, no stored series
        entry["years"] = []
        entry["period"] = "current"
        entry["values"] = {}
    indicators.append(entry)

dash = {
    "phase": "7.3 environmental dashboard",
    "generated_from": [
        "data/indicator_registry.json", "data/district_names.json",
        "data/pm25_district_2015_2024.json", "data/environment_official.csv",
        "data/environment_satellite.json",
    ],
    "note": ("District choropleths/rankings only for district_measured and "
             "district_aggregated_grid. Regional values keyed by region code "
             "only; national by 1700; current values are live point_station "
             "modelled grid values at district reference coordinates and are "
             "never spliced with historical series. Namangan city + Namangan "
             "district is one combined map group for aggregated indicators; "
             "official district series keep both districts separately."),
    "combined_group": COMBINED,
    "regions": [[r["code"], r["name_uz_lat"], r["name_uz_cyrl"], r["name_ru"],
                 r["name_en"], r.get("name_kaa_lat") or r["name_uz_lat"]] for r in names["regions"]],
    "districts": [[d["soato_code"], d["name_uz_lat"], d["name_uz_cyrl"],
                   d["name_ru"], d["name_en"], d.get("name_kaa_lat") or d["name_uz_lat"]] for d in names["districts"]],
    "indicators": indicators,
}

out = root / "data/environment_dashboard.json"
out.write_text(json.dumps(dash, ensure_ascii=False, separators=(",", ":")) + "\n",
               encoding="utf-8")

html_path = root / "map.html"
html = html_path.read_text(encoding="utf-8")
embedded = "/*ENV_DASH_START*/let ENV_DASH;/*ENV_DASH_END*/"  # lazy-loaded JSON, not embedded (perf)
new_html, n = re.subn(r"/\*ENV_DASH_START\*/.*?/\*ENV_DASH_END\*/",
                      lambda _: embedded, html, flags=re.S)
if n != 1:
    raise SystemExit(f"ENV_DASH markers not found exactly once in map.html (n={n})")
html_path.write_text(new_html, encoding="utf-8")
print(f"wrote {out.relative_to(root)} ({out.stat().st_size} bytes), "
      f"{len(indicators)} indicators, embedded in map.html")
