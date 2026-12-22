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
                  "services_pc",
                  # Phase 8.2 district economy (scripts/build_siat_economy.py)
                  "industry_output", "industry_volume_index",
                  "investment_fixed_assets", "investment_fixed_assets_pc",
                  "construction_output", "housing_commissioned_area",
                  "market_services_output", "export_volume", "export_pc",
                  "import_volume", "small_businesses_operating",
                  "small_businesses_new"]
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
check('id="landstats"' in _html and 'id="heatstats"' in _html and "vegetation_fraction_sentinel" in _html and "1714401+1714212" in _html,
      "satellite section/embedded data missing from index.html")

# --- Phase 7.3 environmental dashboard ---
_dash = _json.loads((root / "data/environment_dashboard.json").read_text(encoding="utf-8"))
_map_html = (root / "map.html").read_text(encoding="utf-8")
_m = re.search(r"/\*ENV_DASH_START\*/const ENV_DASH=(.*);/\*ENV_DASH_END\*/", _map_html, re.S)
check(_m is not None, "ENV_DASH embedded block missing from map.html")
if _m:
    check(_json.loads(_m.group(1)) == _dash,
          "embedded ENV_DASH differs from data/environment_dashboard.json; "
          "rerun scripts/build_environment_dashboard.py")
_env_ids = {i["indicator_id"] for i in reg["indicators"] if i["theme"] == "environment"}
check({i["id"] for i in _dash["indicators"]} == _env_ids,
      "dashboard indicators differ from registry environment theme")
check(len(_dash["districts"]) == 206 and len(_dash["regions"]) == 14,
      "dashboard district/region counts wrong")
_combined = _dash["combined_group"]
_groups = (panel_codes - set(_combined.split("+"))) | {_combined}
check(len(_groups) == 205, "map groups != 205")
_reg_by_id = {i["indicator_id"]: i for i in reg["indicators"]}
for _ind in _dash["indicators"]:
    _iid, _support = _ind["id"], _ind["spatial_support"]
    check(_support == _reg_by_id[_iid]["spatial_support"],
          f"{_iid}: dashboard spatial support differs from registry")
    check(_ind["quality_flag"] == _reg_by_id[_iid]["quality_flag"],
          f"{_iid}: dashboard quality flag differs from registry")
    _keys = set(_ind["values"])
    if _support == "district_measured":
        check(_keys == panel_codes, f"{_iid}: district keys incomplete")
    elif _support == "district_aggregated_grid":
        check(_keys == _groups, f"{_iid}: map-group keys != 205 groups/206 districts")
    elif _support == "regional_context":
        check(_keys == region_codes, f"{_iid}: regional keys are not the 14 regions")
        check(not (_keys & panel_codes), f"{_iid}: regional values leaked into district layer")
    elif _support == "national_context":
        check(_keys == {"1700"}, f"{_iid}: national key must be 1700 only")
    elif _support == "point_station":
        check(_keys == set(), f"{_iid}: current point indicator must store no series")
    if _ind["years"]:
        check(all(isinstance(v, list) and len(v) == len(_ind["years"])
                  for v in _ind["values"].values()),
              f"{_iid}: series length differs from years")
_lst_dash = next(i for i in _dash["indicators"]
                 if i["id"] == "summer_lst_population_weighted")
check(sum(v is None for v in _lst_dash["values"].values()) == 28,
      "LST missing groups != 28 (coverage gate must stay visible)")
check('id="indicator"' in _map_html and 'id="ranking"' in _map_html
      and 'id="trend"' in _map_html and 'id="distribution"' in _map_html,
      "environmental dashboard view missing from map.html")


# --- Cleaner layout: tiles deleted, profile mini-maps, colour ramps ---
check("drawEnvTiles" not in _html and "envtile" not in _html and "ENV_TILES" not in _html and "data-env-tile" not in _html,
      "homepage env tiles must stay deleted (cleaner layout)")
_mm = re.search(r"const ENV_MINI=(\{.*?\});\n", _html, re.S)
check(_mm is not None, "ENV_MINI embedded block missing from index.html")
if _mm:
    _mini = _json.loads(_mm.group(1))
    _expected_mini = {i["id"] for i in _dash["indicators"]
                      if i["spatial_support"] != "point_station"}
    check(set(_mini) == _expected_mini,
          f"profile mini-map indicators {sorted(set(_mini) ^ _expected_mini)} differ from dashboard")
    for _iid, _meta in _mini.items():
        _d = next(i for i in _dash["indicators"] if i["id"] == _iid)
        check(_meta["support"] == _d["spatial_support"] and _meta["polarity"] == _d["polarity"]
              and _meta["unit"] == _d["unit"]
              and _meta["year"] == (_d["years"][-1] if _d["years"] else None),
              f"{_iid}: mini-map metadata differs from dashboard data")
check('data-mini="pm25_exposure_population_weighted"' in _html
      and "miniCell(" in _html and "paintMiniMaps" in _html,
      "profile mini-maps missing from index.html")
check('id="smallmultiples"' in _map_html and "renderSmallMultiples" in _map_html,
      "small multiples missing from map.html")
check('id="resetmap"' in _map_html and "flyToBounds" in _map_html
      and "mapZoomed" in _map_html,
      "zoom-to-district / reset control missing from map.html")
_palettes = {}
for _page, _text in (("index.html", _html), ("map.html", _map_html)):
    _mp = re.search(r"const INDICATOR_PALETTES=(\{.*?\});\n", _text, re.S)
    check(_mp is not None, f"{_page}: INDICATOR_PALETTES missing")
    if _mp:
        _palettes[_page] = _json.loads(_mp.group(1))
if len(_palettes) == 2:
    check(_palettes["index.html"] == _palettes["map.html"],
          "indicator colour ramps differ between profile and dashboard")
    _pal = _palettes["map.html"]
    check(set(_pal) == _env_ids, "colour ramps must cover every environmental indicator")
    check(all(len(v) == 5 and all(re.fullmatch(r"#[0-9a-f]{6}", c) for c in v)
              for v in _pal.values()), "colour ramp must be five hex colours")
    check(len({tuple(v) for v in _pal.values()}) == len(_pal),
          "every environmental indicator must have a distinct colour ramp")


# --- Sector-row navigation: every environmental indicator in exactly one sector ---
_sectors = {}
for _page, _text in (("index.html", _html), ("map.html", _map_html)):
    _ms = re.search(r"const ENV_SECTORS=(\[.*?\]);\n", _text, re.S)
    check(_ms is not None, f"{_page}: ENV_SECTORS missing")
    if _ms:
        _sectors[_page] = _json.loads(_ms.group(1))
    check('id="sectorbar"' in _text and "sectorbar" in _text,
          f"{_page}: sector bar missing")
if len(_sectors) == 2:
    check(_sectors["index.html"] == _sectors["map.html"],
          "sector definitions differ between profile and dashboard")
    _secs = _sectors["map.html"]
    _sec_ids = [x["id"] for x in _secs]
    check(_sec_ids == ["overview", "air", "land", "heat-water", "housing", "regional"], f"sector ids {_sec_ids}")
    _assigned = [iid for x in _secs for iid in x["indicators"]]
    check(len(_assigned) == len(set(_assigned)),
          "an environmental indicator is assigned to more than one sector")
    check(set(_assigned) == _env_ids,
          f"sector coverage differs from registry environment theme: "
          f"{sorted(set(_assigned) ^ _env_ids)}")
    for _sec in _secs:
        for _lang in ("uz-Latn", "uz-Cyrl", "kaa", "ru", "en"):
            check(bool(_sec["labels"].get(_lang)),
                  f"sector {_sec['id']}: missing {_lang} label")
        check(f'id="sector-{_sec["id"]}" data-sector-panel="{_sec["id"]}"' in _html,
              f"profile sector panel missing: {_sec['id']}")
        check(f'data-sector-heading="{_sec["id"]}"' in _html,
              f"profile sector heading missing: {_sec['id']}")
check("sectorIndicators()" in _map_html and "selectSector" in _map_html
      and 'searchParams.set("sector"' in _map_html,
      "dashboard sector filtering / URL state missing")
check("selectSector" in _html and 'searchParams.set("sector"' in _html,
      "profile sector navigation / URL state missing")
check("IntersectionObserver" not in _html and "scrollIntoView" not in _html,
      "stacked-sector scroll-spy must stay deleted (cleaner layout)")
check("applySector" in _html and "p.hidden=p.dataset.sectorPanel!==id" in _html
      and _html.count('data-sector-panel=') == 6
      and _html.count('hidden><h2 data-sector-heading=') == 5,
      "exactly one sector panel visible logic missing")
check('id="langslot"' in _html and 'id="langslot"' in _map_html
      and 'id="search"' in _html.split("</header>")[0],
      "one-row top bar (logo/search/language) missing")
check("flex-wrap:nowrap" in _html and "flex-wrap:nowrap" in _map_html
      and "overflow-x:auto" in _html and "overflow-x:auto" in _map_html,
      "sector bar must stay one row (nowrap + horizontal scroll on mobile)")


# --- Phase 8.0 historical context + crosswalk ---
_hist = json.loads((root / "data/historical_context.json").read_text(encoding="utf-8"))
_cross = json.loads((root / "data/admin_crosswalk.json").read_text(encoding="utf-8"))
for _iid, _s in _hist["series"].items():
    check(_iid in ids, f"historical indicator {_iid} missing from registry")
    check(_s["spatial_support"] == "national_context",
          f"{_iid} must stay national_context")
    _years = sorted(map(int, _s["points"]))
    check(_years[0] == 1991, f"{_iid} earliest year {_years[0]} != 1991")
    check(all(v > 0 for v in _s["points"].values()),
          f"{_iid} has placeholder zero")
_panel_rows = list(csv.DictReader(open(root / "data/SIAT_panel.csv", encoding="utf-8-sig")))
check(all(not r["population"] or float(r["population"]) > 0 for r in _panel_rows),
      "panel population contains placeholder zero")
check(min(int(r["year"]) for r in _panel_rows) == 2010,
      "panel earliest year changed; update docs/HISTORICAL_INVENTORY.md")
_m = re.search(r"const HIST=(\{.*?\});\nconst ADMIN=", _html, re.S)
check(_m is not None, "embedded HIST missing from index.html")
if _m:
    _emb = json.loads(_m.group(1))
    check(_emb["national_population"] == _hist["series"]["national_population"]["points"],
          "embedded national population != data/historical_context.json")
    check(_emb["breaks"] == _cross["breaks_by_soato"],
          "embedded breaks != data/admin_crosswalk.json")
_hist_html = (root / "history.html").read_text(encoding="utf-8")
check("const BREAKS=" in _hist_html and 'id="breaknote"' in _hist_html,
      "history explorer break flags missing")
check((root / "docs/HISTORICAL_INVENTORY.md").exists(),
      "docs/HISTORICAL_INVENTORY.md missing")


# --- Phase 8.1 administrative history ---
_names = {d["soato_code"] for d in json.loads(
    (root / "data/district_names.json").read_text(encoding="utf-8"))["districts"]}
_ev_ids = set()
for _e in _cross["events"]:
    check(_e["id"] not in _ev_ids, f"duplicate event {_e['id']}"); _ev_ids.add(_e["id"])
    check(_e["type"] in {"formation", "merger", "rename", "boundary_transfer"},
          f"bad event type {_e['id']}")
    check(_e["confidence"] in _cross["confidence_levels"], f"bad confidence {_e['id']}")
    check(_e["source_url"].startswith("http"), f"event {_e['id']} missing source URL")
    check(2010 <= int(_e["date"][:4]) <= _e["effect_year"] <= 2026,
          f"event {_e['id']} date/effect year inconsistent")
    for _d in _e["districts"]:
        check(_d["soato_code"] in _names, f"event {_e['id']} unknown SOATO {_d['soato_code']}")
for _b in _cross["breaks"]:
    check(_b["soato_code"] in _names and _b["event_id"] in _ev_ids,
          f"break {_b['soato_code']} unresolved")
    check(abs(_b["pct_change"]) > 12, f"break {_b['soato_code']} under threshold")
check(len(_cross["breaks"]) == 14, "expected 14 flagged breaks")
for _code, _a in _cross["aliases"].items():
    check(_code in _names and _a["aliases"] and _a["former_name"],
          f"alias {_code} does not resolve")
_ma = re.search(r"const ADMIN=(\{.*?\});\nfunction drawAdmin", _html, re.S)
check(_ma is not None, "embedded ADMIN missing from index.html")
if _ma:
    _adm = json.loads(_ma.group(1))
    check(_adm["events"] == _cross["events"], "embedded ADMIN events != crosswalk")
    check(_adm["aliases"] == _cross["aliases"], "embedded ADMIN aliases != crosswalk")
    check(_adm["breaks"] == _cross["breaks"], "embedded ADMIN breaks != crosswalk")
check('id="admintimeline"' in _html and "drawAdmin" in _html,
      "admin timeline missing from Overview")
check((root / "docs/ADMIN_HISTORY.md").exists(), "docs/ADMIN_HISTORY.md missing")
_lang_js = (root / "language.js").read_text(encoding="utf-8")
check("],," not in _lang_js and "]\n[" not in _lang_js,
      "language.js sparse/missing-comma row would break translations at runtime")

# --- Phase 8.2 economic indicators ---
_econ_ids = ["industry_output", "industry_volume_index", "investment_fixed_assets",
             "investment_fixed_assets_pc", "construction_output",
             "housing_commissioned_area", "market_services_output",
             "export_volume", "export_pc", "import_volume",
             "small_businesses_operating", "small_businesses_new"]
for _iid in _econ_ids:
    check(_iid in ids and _iid in dictionary, f"{_iid}: economy indicator missing")
    _vals = [r for r in panel if r[_iid].strip() != ""]
    check(len({r["soato_code"] for r in _vals}) == 206,
          f"{_iid}: district coverage incomplete")
    check(all(float(r[_iid]) >= 0 for r in _vals), f"{_iid}: negative value")
    # zero only where the district existed that year (population present)
    check(all(float(r[_iid]) != 0 or (r["population"].strip()
              and float(r["population"]) > 0) for r in _vals),
          f"{_iid}: zero published for a district that did not exist yet")
    check("current prices" in _reg_by_id[_iid]["unit"]
          or _iid in ("industry_volume_index", "housing_commissioned_area",
                      "export_volume", "export_pc", "import_volume",
                      "small_businesses_operating", "small_businesses_new"),
          f"{_iid}: nominal series must be labelled current prices")
_ctx = json.loads((root / "data/economy_context.json").read_text(encoding="utf-8"))
_crows = list(csv.DictReader(open(root / "data/economy_context.csv", encoding="utf-8")))
for _iid, _meta in _ctx["indicators"].items():
    check(_meta["spatial_support"] == "regional_context",
          f"{_iid}: economy context must stay regional")
    check(set(_meta["latest"]) <= region_codes and len(_meta["latest"]) >= 13,
          f"{_iid}: latest keys are not (nearly) the 14 regions")
    check(not (set(_meta["latest"]) & panel_codes),
          f"{_iid}: regional economy leaked into districts")
    _r = [r for r in _crows if r["indicator_id"] == _iid]
    check(_reg_by_id[_iid]["coverage"]["observations"] == len(_r),
          f"{_iid}: registry coverage stale")
    check(all(r["geography_code"] in region_codes for r in _r),
          f"{_iid}: context csv has non-region rows")
check("grp_regional" in _ctx["indicators"]
      and "grp_per_capita" not in ids,
      "regional GRP context missing or GRP per capita re-added")
_me = re.search(r"/\*ECONCTX_START\*/const ECONCTX=(.*);/\*ECONCTX_END\*/", _html, re.S)
check(_me is not None, "embedded ECONCTX missing from index.html")
if _me:
    check(json.loads(_me.group(1)) == _ctx,
          "embedded ECONCTX differs from data/economy_context.json")
check('id="econregstats"' in _html and "drawEconContext" in _html,
      "regional economic context table missing from Region sector")
check("Aholi va bandlik" in _html and "Sog‘liq va infratuzilma" in _html,
      "grouped latest-statistics headers missing")
check((root / "docs/SIAT_ECON_INVENTORY.md").exists(),
      "docs/SIAT_ECON_INVENTORY.md missing")


# --- Inline script syntax (Phase 7.1 script-break regression guard) ---
import shutil as _shutil, subprocess as _subprocess, tempfile as _tempfile
_node = _shutil.which("node")
if _node:
    for _page in ("index.html", "history.html", "map.html"):
        _html_page = (root / _page).read_text(encoding="utf-8")
        for _n, _script in enumerate(re.findall(r"<script>(.*?)</script>", _html_page, re.S)):
            with _tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                              encoding="utf-8") as _tmp:
                _tmp.write(_script)
                _tmp_path = _tmp.name
            _res = _subprocess.run([_node, "--check", _tmp_path],
                                   capture_output=True, text=True)
            check(_res.returncode == 0,
                  f"{_page} inline script {_n} fails node --check: {_res.stderr[:300]}")
    _res = _subprocess.run([_node, "--check", str(root / "language.js")],
                           capture_output=True, text=True)
    check(_res.returncode == 0, f"language.js fails node --check: {_res.stderr[:300]}")
else:
    print("note: node not found, inline script syntax check skipped")


if failures:
    print("FAIL")
    for msg in failures:
        print(" -", msg)
    sys.exit(1)
print(f"OK: {len(ids)} registry indicators, {len(rows)} translation rows, "
      f"{universe} districts in {len(region_codes)} regions, "
      f"names uz-Latn/uz-Cyrl/ru/en {universe}/{universe}, kaa {kaa}/{universe}, "
      f"links/IDs/headers clean")
