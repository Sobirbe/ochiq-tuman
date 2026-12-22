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


# --- District names and region membership ---
names = json.loads((root / "data/district_names.json").read_text(encoding="utf-8"))
panel_codes = {r["soato_code"] for r in panel}
name_codes = [d["soato_code"] for d in names["districts"]]
check(len(name_codes) == len(set(name_codes)), "duplicate district in district_names.json")
check(set(name_codes) == panel_codes, "district_names.json codes differ from panel")
region_codes = {r["code"] for r in names["regions"]}
check(len(region_codes) == 14, f"expected 14 regions, got {len(region_codes)}")
counts = {}
for d in names["districts"]:
    check(d["region_code"] == d["soato_code"][:4], f"{d['soato_code']}: region_code is not SOATO prefix")
    check(d["region_code"] in region_codes, f"{d['soato_code']}: unknown region {d['region_code']}")
    counts[d["region_code"]] = counts.get(d["region_code"], 0) + 1
    for field in ("name_uz_lat", "name_uz_cyrl", "name_ru", "name_en"):
        check(bool(d.get(field)), f"{d['soato_code']}: missing {field}")
check(sum(counts.values()) == universe, "region counts do not sum to district universe")
kaa = sum(1 for d in names["districts"] if d.get("name_kaa_lat"))
index_html = (root / "index.html").read_text(encoding="utf-8")
for code in panel_codes:
    check(code in index_html, f"{code}: missing from embedded district data in index.html")
for token in ('id="region"', 'id="locator"', 'id="inset"', 'id="search"'):
    check(token in index_html, f"index.html missing {token}")
check("GRP per capita" not in index_html and "YAHM jon boshiga" not in index_html,
      "GRP per capita must not appear on the district profile")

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

# --- Phase 7.0 PM2.5 district series ---
import csv as _csv, json as _json
_pm = _json.loads((root / "data/pm25_district_2015_2024.json").read_text(encoding="utf-8"))
check(_pm["years"] == list(range(2015, 2025)), "pm25 years")
check(len(_pm["districts"]) == 205, "pm25 district groups != 205")
check(all(len(v) == 10 and all(0 < x < 200 for x in v) for v in _pm["districts"].values()),
      "pm25 values missing/zero/implausible")
_rows = list(_csv.DictReader(open(root / "data/pm25_district_2015_2024.csv", encoding="utf-8")))
check(len(_rows) == 2050, "pm25 csv rows != 2050")
check(all(float(r["pm25_population_weighted_ugm3"]) > 0 for r in _rows), "pm25 csv zero/missing")
_html = (root / "index.html").read_text(encoding="utf-8")
check("pm25chart" in _html and "1714401+1714212" in _html, "pm25 embedded series missing")

# --- Phase 7.1 official environment series ---
_env = _json.loads((root / "data/environment_official.json").read_text(encoding="utf-8"))
_erows = list(_csv.DictReader(open(root / "data/environment_official.csv", encoding="utf-8")))
check(len(_erows) == 10682, f"environment csv rows {len(_erows)} != 10682")
for _iid, _meta in _env["indicators"].items():
    _r = [r for r in _erows if r["indicator_id"] == _iid]
    check(bool(_r), f"{_iid}: no environment rows")
    check(all(r["spatial_support"] == _meta["spatial_support"] for r in _r),
          f"{_iid}: spatial support mismatch")
    if _meta["spatial_support"] == "district_measured":
        check({r["geography_code"] for r in _r} == panel_codes,
              f"{_iid}: district coverage incomplete")
    else:
        check(not ({r["geography_code"] for r in _r} & panel_codes),
              f"{_iid}: context indicator leaked into districts")
    _reg_entry = next((i for i in reg["indicators"] if i["indicator_id"] == _iid), None)
    check(_reg_entry is not None, f"{_iid}: missing from registry")
    if _reg_entry:
        check(_reg_entry["coverage"]["observations"] == len(_r),
              f"{_iid}: registry coverage stale")
check('id="envstats"' in _html and 'id="regstats"' in _html and "sewage_share" in _html,
      "environment section/embedded data missing from index.html")
check((root / "docs/SIAT_ENV_INVENTORY.md").exists(), "SIAT env inventory missing")

# --- Phase 7.2 satellite environment series ---
_sat = _json.loads((root / "data/environment_satellite.json").read_text(encoding="utf-8"))
_srows = list(_csv.DictReader(open(root / "data/environment_satellite.csv", encoding="utf-8")))
check(len(_srows) == 1025, f"satellite csv rows {len(_srows)} != 1025")
for _iid, _meta in _sat["indicators"].items():
    _r = [r for r in _srows if r["indicator_id"] == _iid]
    check(len(_r) == 205, f"{_iid}: satellite groups {len(_r)} != 205")
    _pub = [r for r in _r if r["value"] != ""]
    check(len(_pub) == len(_meta["districts"]), f"{_iid}: published count differs csv/json")
    check(all(r["spatial_support"] == "district_aggregated_grid" and r["quality_flag"] == "modelled" for r in _r),
          f"{_iid}: satellite rows must be district_aggregated_grid/modelled")
    check(all(0 <= float(r["coverage_share"]) <= 1 for r in _r), f"{_iid}: coverage share out of range")
    for r in _pub:
        check(abs(float(r["value"]) - _meta["districts"][r["district_code"]]) < 0.005,
              f"{_iid}/{r['district_code']}: csv/json value mismatch")
    _reg_entry = next((i for i in reg["indicators"] if i["indicator_id"] == _iid), None)
    check(_reg_entry is not None and _reg_entry["coverage"]["observations"] == len(_pub),
          f"{_iid}: registry coverage stale")
_lst = [r for r in _srows if r["indicator_id"] == "summer_lst_population_weighted"]
check(all(r["value"] == "" or float(r["coverage_share"]) >= 0.5 for r in _lst),
      "LST published below 50% population coverage")
check("sq.m per person" not in _html, "excluded housing-area placeholder leaked into embedded ENV")
check('id="satstats"' in _html and "vegetation_fraction_sentinel" in _html and "1714401+1714212" in _html,
      "satellite section/embedded data missing from index.html")

if failures:
    print("FAIL")
    for msg in failures:
        print(" -", msg)
    sys.exit(1)
print(f"OK: {len(ids)} registry indicators, {len(rows)} translation rows, "
      f"{universe} districts in {len(region_codes)} regions, "
      f"names uz-Latn/uz-Cyrl/ru/en {universe}/{universe}, kaa {kaa}/{universe}, "
      f"links/IDs/headers clean")
