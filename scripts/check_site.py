"""Lightweight repository checks: registry, translations, links, IDs, CSV headers.

Run from the repository root: python3 scripts/check_site.py
Exits non-zero and prints every failure found.
"""
import csv
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)


# --- CSV headers unchanged ---
expected_panel = ["district_id", "soato_code", "district_name_uz_lat", "year",
                  "population", "births_rate", "net_migration", "age65_share",
                  "kids_3_5", "kids_7_13", "unemployment", "employed", "wage",
                  "enterprises_rate", "new_firms_rate", "doctors_rate",
                  "beds_rate", "outpatient", "water_share", "retail_pc",
                  "services_pc"]
with open(root / "data/SIAT_panel.csv", encoding="utf-8-sig", newline="") as f:
    panel = list(csv.DictReader(f))
    check(f.name and panel, "panel empty")
check(list(panel[0]) == expected_panel, f"panel header changed: {list(panel[0])}")
with open(root / "data/SIAT_dictionary.csv", encoding="utf-8-sig", newline="") as f:
    dictionary = {r["indicator_id"]: r for r in csv.DictReader(f)}

# --- Registry validity and consistency ---
reg = json.loads((root / "data/indicator_registry.json").read_text(encoding="utf-8"))
ids = [i["indicator_id"] for i in reg["indicators"]]
check(len(ids) == len(set(ids)), "duplicate indicator_id in registry")
for iid in dictionary:
    check(iid in ids, f"dictionary indicator {iid} missing from registry")
universe = len({r["soato_code"] for r in panel})
check(reg["district_universe"] == universe,
      f"registry universe {reg['district_universe']} != panel {universe}")
for ind in reg["indicators"]:
    iid = ind["indicator_id"]
    check(ind["tier"] in reg["tiers"], f"{iid}: bad tier {ind['tier']}")
    check(ind["spatial_support"] in reg["spatial_support_classes"],
          f"{iid}: bad spatial_support {ind['spatial_support']}")
    for lang in ("uz-Latn", "uz-Cyrl", "kaa", "ru", "en"):
        check(bool(ind["labels"].get(lang)), f"{iid}: missing {lang} label")
    if iid in dictionary:
        vals = [r for r in panel if r[iid].strip() != ""]
        cov = ind["coverage"]
        check(cov["observations"] == len(vals), f"{iid}: coverage observations stale")
        check(cov["districts_with_data"] == len({r['soato_code'] for r in vals}),
              f"{iid}: coverage districts stale")
        check(cov["years"] == [int(min(r['year'] for r in vals)),
                               int(max(r['year'] for r in vals))],
              f"{iid}: coverage years stale")
        check(ind["unit"] == dictionary[iid]["unit"], f"{iid}: unit differs from dictionary")
    if ind["spatial_support"] in ("regional_context", "national_context"):
        check(ind["coverage"]["districts_with_data"] in (0, None),
              f"{iid}: context indicator must not claim district coverage")

# --- Translation rows: every row has key + 5 languages, no empty cells ---
lang_js = (root / "language.js").read_text(encoding="utf-8")
rows = re.findall(r'\[((?:"(?:[^"\\]|\\.)*"\s*,?\s*){6})\]', lang_js)
check(len(rows) >= 40, f"only {len(rows)} translation rows parsed")
for row in rows:
    cells = re.findall(r'"((?:[^"\\]|\\.)*)"', row)
    check(len(cells) == 6 and all(c.strip() for c in cells),
          f"incomplete translation row: {cells[:1]}")

# --- Internal links and duplicate IDs ---
for page in ("index.html", "history.html", "map.html"):
    html = (root / page).read_text(encoding="utf-8")
    seen = re.findall(r'id="([^"]+)"', html)
    check(len(seen) == len(set(seen)), f"{page}: duplicate element IDs")
    for href in re.findall(r'(?:href|src)="([^"#]+)"', html):
        if href.startswith(("http://", "https://", "data:")):
            continue
        target = href.split("?")[0]
        if target in ("", "./"):
            continue
        # Generated at deploy time by the Pages workflow, not committed.
        if target in ("data/district_area.json", "data/district_maps.geojson"):
            continue
        check((root / target).exists(), f"{page}: broken internal link {href}")

if failures:
    print("FAIL")
    for msg in failures:
        print(" -", msg)
    sys.exit(1)
print(f"OK: {len(ids)} registry indicators, {len(rows)} translation rows, "
      f"{universe} districts, links/IDs/headers clean")
