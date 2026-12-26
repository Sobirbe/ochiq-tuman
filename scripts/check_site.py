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
                  "small_businesses_new",
                  # Phase 8.3 district social (scripts/build_siat_social.py)
                  "pupils_total", "hospitals", "doctors_count",
                  "hospital_beds", "vaccination_tetanus",
                  "vaccination_measles", "incidence_acute_intestinal",
                  "incidence_viral_hepatitis", "incidence_measles",
                  "incidence_brucellosis", "housing_stock_area",
                  "dwellings_total", "dwellings_apartment_buildings",
                  "dwellings_individual_houses", "dwellings_1_room",
                  "dwellings_2_rooms", "dwellings_3_rooms",
                  "dwellings_4_rooms", "dwellings_5_rooms",
                  "dwellings_6plus_rooms", "commissioned_school_places",
                  "commissioned_hospital_beds",
                  "commissioned_polyclinic_visits",
                  "commissioned_water_networks",
                  "commissioned_gas_networks"]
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
# Phase 14.0: no mixed-script homoglyphs in names (Latin A/p inside Cyrillic
# names, Cyrillic а inside English names — found in the SIAT source names).
for _grp in ("regions", "districts"):
    for _d in names[_grp]:
        for _field, _val in _d.items():
            if not isinstance(_val, str) or not _field.startswith("name_"):
                continue
            _latin = any("a" <= c.lower() <= "z" for c in _val)
            _cyr = any("\u0400" <= c <= "\u04ff" for c in _val)
            check(not (_latin and _cyr),
                  f"mixed-script homoglyph in {_grp} {_field}: {_val!r}")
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
check(len(_erows) == 10389, f"environment csv rows {len(_erows)} != 10389 (10682 - 293 corrected)")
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
check("/*ENV_DASH_START*/let ENV_DASH;/*ENV_DASH_END*/" in _map_html and "data/environment_dashboard.json" in _map_html, "ENV_DASH not lazy-loaded from data/environment_dashboard.json")
_env_ids = {i["indicator_id"] for i in reg["indicators"]
            if i["theme"] == "environment"
            and not i["indicator_id"].startswith("imrs_")}  # IMRS panels, not dashboard series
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
    # Profile has an eighth tab (Research data centre, after Region);
    # the map page keeps the seven theme tabs for catalogue filtering.
    check(_sectors["index.html"][:7] == _sectors["map.html"]
          and len(_sectors["index.html"]) == 8
          and _sectors["index.html"][7]["id"] == "datacentre",
          "sector definitions differ between profile and dashboard")
    _secs = _sectors["index.html"]
    _sec_ids = [x["id"] for x in _secs]
    check(_sec_ids == ["overview", "people", "economy", "housing-services", "environment", "budget", "region", "datacentre"], f"sector ids {_sec_ids}")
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
        if _sec["id"] == "datacentre":
            # Panel keeps id="datacentre" (legacy #datacentre alias);
            # full heading inside, short tab label in ENV_SECTORS.
            check('id="datacentre" data-sector-panel="datacentre" hidden' in _html
                  and "<h2>Research data centre</h2>" in _html,
                  "profile data-centre panel/heading missing")
        else:
            check(f'id="sector-{_sec["id"]}" data-sector-panel="{_sec["id"]}"' in _html,
                  f"profile sector panel missing: {_sec['id']}")
            check(f'data-sector-heading="{_sec["id"]}"' in _html,
                  f"profile sector heading missing: {_sec['id']}")
check("sectorIndicators()" in _map_html and "selectSector" in _map_html
      and 'searchParams.set("sector"' in _map_html,
      "dashboard sector filtering / URL state missing")
check("selectSector" in _html and 'searchParams.set("sector"' in _html,
      "profile sector navigation / URL state missing")
# Data-centre tab (Sobir 2026-12-23): after Region panel, entry points and
# deep links open it, lazy loaders fire only on tab open (PR #24 guard:
# hidden data centre must not preload catalogue/research tools on landing).
check(_html.index('id="sector-region"') < _html.index('id="datacentre" data-sector-panel'),
      "data-centre panel must follow Region panel")
check('href="?sector=datacentre"' in _html and "openDataCentre" in _html
      and 'q.get("sector")==="datacentre"||location.hash==="#datacentre"' in _html,
      "data-centre entry points / deep link / legacy alias missing")
# Phase 15: catalogue loads on tab open; research tools (panel+codebook)
# defer until their section nears the viewport (maybeLoad).
check("ot-datacentre-open" in _html
      and _html.count('addEventListener("ot-datacentre-open",load)') == 1
      and _html.count('addEventListener("ot-datacentre-open",maybeLoad)') == 1
      and 'if(dc.hidden)return' in _html,
      "data-centre lazy loaders must fire on tab open only "
      "(research tools near-viewport, Phase 15)")
check("IntersectionObserver" not in _html and "scrollIntoView" not in _html,
      "stacked-sector scroll-spy must stay deleted (cleaner layout)")
check("applySector" in _html and "p.hidden=p.dataset.sectorPanel!==id" in _html
      and _html.count('data-sector-panel=') == 8
      and _html.count('hidden><h2 class="sr-only" data-sector-heading=') == 6,
      "exactly one sector panel visible logic missing")
check('id="langslot"' in _html and 'id="langslot"' in _map_html
      and 'id="search"' in _html.split("</header>")[0],
      "one-row top bar (logo/search/language) missing")
check("flex-wrap:nowrap" in _html and "flex-wrap:nowrap" in _map_html
      and "overflow-x:auto" in _html and "overflow-x:auto" in _map_html,
      "sector bar must stay one row (nowrap + horizontal scroll on mobile)")

# --- No-data map presentation + latest-available default (2026-12-23) ---
check("nodata-hatch" in _map_html and "url(#nodata-hatch)" in _map_html
      and "sw nodata" in _map_html and "missingCount" in _map_html,
      "map.html: grey-hatched no-data fill / legend count missing")
check("nodata-hatch-" in _html and "missingMini" in _html,
      "index.html: mini-map grey-hatched no-data fill missing")
check("#d9dee3" not in _map_html and "#d9dee3" not in _html,
      "near-white no-data fill #d9dee3 must stay deleted")
check("function defaultYear(ind)" in _map_html
      and "0.9*max" in _map_html and "defaultYear(indicator())" not in _map_html
      and "sel.value=ind.years.includes(+preferred)?preferred:defaultYear(ind)" in _map_html,
      "map.html: coverage-aware latest-available default year missing")
check("function noDataReason(ind,group,year)" in _map_html
      and "FORMATION_YEAR" in _map_html
      and "Satellite coverage too thin" in _map_html,
      "map.html: no-data reason derivation missing")
_lang_js = (root / "language.js").read_text(encoding="utf-8")
for _key in ("No data published for this year",
             "District not yet in the statistics in {year} (from {formed})",
             "Latest available year: {year}",
             "Grey hatched areas have no published data"):
    check(_key in _lang_js, f"language.js: no-data translation row missing: {_key}")

# Regional borders overlay (2026-12-23): dissolved by SOATO prefix via
# even-odd exterior clip, on landing/locator/inset/mini-maps + map page.
check("function regionBorderOverlay" in _html
      and _html.count("regionBorderOverlay(") >= 5
      and "region-border" in _html,
      "index.html: regional border overlay missing")
check("function regionBorderOverlay" in _map_html
      and "drawLeafletRegionBorders" in _map_html
      and _map_html.count("regionBorderOverlay(") >= 5,
      "map.html: regional border overlay missing")
# Borders: inline style stroke-width (page CSS overrides the attribute), but
# softened slate at roughly half the PR #18 thickness (Sobir 2026-12-23:
# "too dark and thick") while staying above district lines.
for _src, _name in ((_html, "index.html"), (_map_html, "map.html")):
    check('style="stroke:#5a7186;stroke-width:' in _src
          and "#10283d" not in _src,
          f"{_name}: region borders need softened slate inline stroke")
# Aral Sea basemap context + subtle clean map frame (Sobir 2026-12-23).
check("OT_ARAL" in _lang_js and "OTAralSvg" in _lang_js
      and "Natural Earth" in _lang_js,
      "language.js: Aral Sea geometry/helper missing")
check("OTAralSvg" in _html and "aral-note" not in _html
      and "#landingmap{" in _html and "background:#ede9df" in _html,
      "index.html: Aral overlay / basemap missing or legend returned")
check("aralForFeatures" in _map_html and "OT_ARAL" in _map_html
      and "background:#ede9df" in _map_html,
      "map.html: Aral overlay / basemap missing")
for _key in ("Aral Sea: remaining water",
             "Aral Sea: exposed bed since the late 1950s"):
    check(_key in _lang_js, f"language.js: Aral translation row missing: {_key}")
# Aral colours must survive page CSS: inline style in OTAralSvg (fill=
# attributes lose to #landingmap path{fill:...} and water/bed rendered the
# same colour), legend swatches matching map fills exactly.
check('style="fill:#5b9bd5' in _lang_js and 'style="fill:#e3c98f' in _lang_js
      and 'fill="#7fb6d9"' not in _lang_js and 'fill="#e9dcbc"' not in _lang_js,
      "language.js: Aral water/bed need strong inline-style fills")
check("#landingmap path{fill:" not in _html
      and ".aral-water-path{fill:#5b9bd5!important}" in _html
      and ".aral-dry-path{fill:#e3c98f!important}" in _html,
      "index.html: landing CSS must not override Aral fills")
check('fillColor:"#5b9bd5",fillOpacity:0.92' in _map_html
      and 'fillColor:"#e3c98f",fillOpacity:0.72' in _map_html
      and '"aral-water","Aral Sea' not in _map_html,
      "map.html: Leaflet Aral fills must match SVG; no Aral legend")
# Race guard (Sobir 2026-12-23): language.js loads after index inline
# scripts, so a fast/cached geojson can draw before OT_ARAL exists and
# the Aral/rivers vanish. language.js must announce readiness and
# index must redraw landing/locator/mini-maps on that event.
check("ot-aral-ready" in _lang_js and "dispatchEvent" in _lang_js,
      "language.js: must dispatch ot-aral-ready after defining Aral geometry")
check('addEventListener("ot-aral-ready"' in _html
      and "drawLandingMap()" in _html.split('ot-aral-ready',1)[1][:220],
      "index.html: must redraw maps on ot-aral-ready (Aral race)")
check("locator-context" in _html and "locator-context-label" in _html,
      "index.html: locator enclave context fill/label missing")
# Locator v5 (Sobir approved 2026-12-23): nation box top-left, region box
# top-right, names centred between, district enlarged below, no caption
# under the district panel, neighbour labels with collision dropping.
check('class="locator-v5"' in _html and 'id="districtmap"' in _html
      and 'class="loc-nation"' in _html and 'class="loc-region"' in _html
      and 'class="loc-names"' in _html and 'class="loc-district"' in _html,
      "index.html: locator v5 structure missing")
_v5=_html.split('class="locator-v5"',1)[1].split('id="maplink"',1)[0]
check(_v5.index('id="inset"')<_v5.index('id="name"')<_v5.index('id="locator"')<_v5.index('id="districtmap"'),
      "index.html: locator v5 order must be nation, names, region, district")
check("<figcaption" not in _v5.split('id="districtmap"',1)[1],
      "index.html: no caption under enlarged district panel (name is on top)")
check("neighbour-label" in _html and "neighbour-region-label" in _html
      and "candidates.sort" in _html and "placed.push" in _html,
      "index.html: neighbour labels / collision dropping missing")
check('class="locator"' not in _html,
      "index.html: old locator layout must stay replaced")
# Neighbour interactivity (v1.2.1): rich tooltip (name + population year +
# composite/rank), hover/focus lift + label scale, other-region context
# clickable (never pointer-events:none), data-district-code stamped for
# report delegation, labels linked to their polygon by map group.
check('id="neighbour-tooltip"' in _html and "function neighbourInfo" in _html
      and "function showNeighbourTooltip" in _html
      and "dataset.districtCode" in _html and "dataset.districtGroup" in _html
      and "data-label-for" in _html and "neighbour-label-active" in _html
      and ".neighbour-path:not(.selected):hover" in _html
      and ".neighbour-path:not(.selected):focus-visible" in _html
      and "translateY(-2px) scale(1.025)" in _html
      and ".neighbour-label-active{transform:scale(1.18)" in _html
      and 'mkPath(f,proj,"locator-context")' in _html
      and 'class="locator-context" d="' not in _html,
      "index.html: neighbour tooltip/lift/label/context interactivity missing")
_nb = _html.split("function neighbourInfo", 1)[1].split("function drawLocator", 1)[0]
check('"Aholi soni"' in _nb and '"Kompozit indeks"' in _nb
      and "pop.year" in _nb and "comp.rank" in _nb and "(2025)" in _nb,
      "index.html: neighbour tooltip must carry population year + composite/rank")
for _key in ("Kompozit indeks", "Profilni oçiş"):
    check(f'"{_key}"' in _lang_js,
          f"language.js: neighbour translation row missing: {_key}")

# On-demand district/region reports (Sobir 2026-12-23): chosen district /
# chosen region, current language, print-isolated A4, no pre-generated PDFs.
check('id="district-report-btn"' in _html and 'id="region-report-btn"' in _html
      and 'id="report-overlay"' in _html and "function districtReport(year)" in _html
      and "function regionReport(year)" in _html
      and "function sectorReport(level,sector,year)" in _html
      and "function nationalReport(year)" in _html
      and 'id="report-level"' in _html and 'id="district-report-sector"' in _html
      and 'id="district-report-year"' in _html and 'id="region-report-year"' in _html and "body.reporting" in _html
      and "@page{size:A4" in _html and 'report=district' in _html,
      "index.html: district/region report feature missing")
# Report neighbours (v1.2.1): cloned locators keep data-district-code and
# delegated click/Enter switches district, reopening the same report;
# hover lift is screen-only (print reset).
check("async function switchReportDistrict" in _html
      and "openReport(currentReport.kind)" in _html
      and "switchReportDistrict(p.dataset.districtCode,false)" in _html
      and "switchReportDistrict(p.dataset.districtCode,true)" in _html
      and 'closest("[data-district-code]")' in _html
      and "@media print{#neighbour-tooltip{display:none!important}" in _html
      and "#report-doc .neighbour-path" in _html,
      "index.html: report neighbour delegation/print guard missing")
for _key in ("District report (PDF)", "Region report (PDF)",
             "District barometer", "Region barometer", "Report methods note"):
    check(_key in _lang_js, f"language.js: report translation row missing: {_key}")

# Analytical report (Sobir 2026-12-25, approved sample generalised to all
# districts): socio-economic only, core argument first, five languages,
# deep link ?soato=...&report=analytical. Environment is headline PM2.5 +
# summer land-surface temperature crosslinked to Ochiq EcoAtlas; there
# must be no ecological analysis section in the analytical block.
_ana_start = _html.find("/* ===== Analytical report")
_ana_end = _html.find("let reportTitle=", _ana_start)
_ana = _html[_ana_start:_ana_end] if _ana_start >= 0 and _ana_end > _ana_start else ""
check(bool(_ana) and 'id="analytical-report-btn"' in _html
      and "function analyticalReport(level,year)" in _ana
      and "function analyticalDistrictReport(year)" in _ana
      and "function analyticalTerritoryReport(level,year)" in _ana
      and 'q.get("report")==="analytical"' in _html
      and "ochiq-ecoatlas" in _ana
      and "anaChoropleth" in _ana and "anaPriorities" in _ana,
      "index.html: analytical report feature missing")
check('"Analytical report"' in _lang_js,
      "language.js: Analytical report translation row missing")
# Five-language completeness: every ANA template carries all five keys.
_ana_counts = {lang: _ana.count(f'"{lang}":') for lang in
               ("uz-Latn", "uz-Cyrl", "kaa", "ru", "en")}
check(len(set(_ana_counts.values())) == 1 and _ana_counts["en"] >= 80,
      f"analytical report templates not five-language complete: {_ana_counts}")
# Scope guard: no ecological analysis indicators in the analytical block
# (utilities sewage/gas/hot-water/heating are housing services, allowed).
for _eco in ("vegetation_fraction", "vegetation_change", "protected_areas",
             "forest_area", "climatic_water_deficit", "built_up_share",
             "air_pollutant_emissions", "solid_waste"):
    check(_eco not in _ana,
          f"analytical report must stay socio-economic; found {_eco}")
# Narrative guardrails must stay in the generated text.
for _phrase in ("never zero", "not a district value",
                "never called real growth", "not a staffing plan",
                "candidate geometry", "not cohort-component",
                "arithmetic gap"):
    check(_phrase in _ana,
          f"analytical report guardrail phrase missing: {_phrase}")

# Search copy must not advertise SOATO codes (Sobir 2026-12-23: people don't
# know the district code; search still accepts codes silently). Researcher
# references (exports, data centre, codebook) may keep SOATO.
for _phrase in ("Search district or SOATO", "or its SOATO code",
                "yoki SOATO kod", "ёки SOATO код",
                "или код SOATO", "или кода SOATO", "yamasa SOATO kod"):
    check(_phrase not in _html and _phrase not in _map_html
          and _phrase not in _lang_js,
          f"SOATO search phrase must stay removed: {_phrase}")
check('"Search district"' in _lang_js
      and "Type a district name (in any script) — or pick it on the map." in _lang_js,
      "language.js: plain search translation rows missing")
# Search placeholder carries the instruction; no duplicated hint line below
# the search (Sobir 2026-12-23). Landing long placeholder, profile concise.
check("landhint" not in _html
      and "syncSearchPlaceholder" in _html
      and 'placeholder="Type a district name (in any script)' in _html,
      "index.html: search placeholder / duplicated hint regression")

# Primary UI must not display SOATO codes at all (Sobir 2026-12-23 "gone!"):
# header subtitle is region name only, picker options are district + region.
# Silent code search, ?soato= URLs and researcher contexts stay allowed.
for _pat in ('" · SOATO "', 'districtName(o.value)+" · "+o.value',
             'district_name_uz_lat+" · "+code',
             'd.name_uz_lat+" · "+d.soato_code'):
    check(_pat not in _html and _pat not in _map_html,
          f"SOATO code must stay out of primary UI: {_pat}")
check('regionName($("district").value.slice(0,4))+' in _html
      and 'districtName(o.value)+" · "+regionName(o.value.slice(0,4))' in _html,
      "index.html: region-only header / district+region picker labels missing")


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
    check(len({r["soato_code"] for r in _vals}) >= 190,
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
check("/*ECONCTX_START*/let ECONCTX;/*ECONCTX_END*/" in _html and "data/economy_context.json" in _html, "ECONCTX not lazy-loaded from data/economy_context.json")
check('id="econregstats"' in _html and "drawEconContext" in _html,
      "regional economic context table missing from Region sector")
check("Bandlik" in _html and "Iqtisodiyot" in _html,
      "grouped latest-statistics headers missing")
check((root / "docs/SIAT_ECON_INVENTORY.md").exists(),
      "docs/SIAT_ECON_INVENTORY.md missing")


# --- Phase 8.3 social infrastructure ---
_soc_ids = ["pupils_total", "hospitals", "doctors_count", "hospital_beds",
            "vaccination_tetanus", "vaccination_measles",
            "incidence_acute_intestinal", "incidence_viral_hepatitis",
            "incidence_measles", "incidence_brucellosis",
            "housing_stock_area", "dwellings_total",
            "dwellings_apartment_buildings", "dwellings_individual_houses",
            "dwellings_1_room", "dwellings_2_rooms", "dwellings_3_rooms",
            "dwellings_4_rooms", "dwellings_5_rooms",
            "dwellings_6plus_rooms", "commissioned_school_places",
            "commissioned_hospital_beds", "commissioned_polyclinic_visits",
            "commissioned_water_networks", "commissioned_gas_networks"]
for _iid in _soc_ids:
    check(_iid in ids and _iid in dictionary, f"{_iid}: social indicator missing")
    _vals = [r for r in panel if r[_iid].strip() != ""]
    check(len({r["soato_code"] for r in _vals}) >= 190,
          f"{_iid}: district coverage incomplete")
    check(all(float(r[_iid]) >= 0 for r in _vals), f"{_iid}: negative value")
    check(all(float(r[_iid]) != 0 or (r["population"].strip()
              and float(r["population"]) > 0) for r in _vals),
          f"{_iid}: zero published for a district that did not exist yet")
    # placeholder years: no published year may be all-zero
    _by_year = {}
    for r in _vals:
        _by_year.setdefault(r["year"], []).append(float(r[_iid]))
    check(all(any(v > 0 for v in vs) for vs in _by_year.values()),
          f"{_iid}: placeholder all-zero year published")
# known placeholder/discontinued spans stay dropped
check(max(int(r["year"]) for r in panel if r["pupils_total"].strip()) == 2024,
      "pupils_total 2025 placeholder year must stay dropped")
check(max(int(r["year"]) for r in panel if r["housing_stock_area"].strip()) == 2018,
      "housing-stock totals are discontinued after 2018 (zero placeholders)")
check(all(r["year"] != "2024" for r in panel
          if r["incidence_viral_hepatitis"].strip()),
      "disease incidence 2024 placeholder year must stay dropped")
_sctx = json.loads((root / "data/social_context.json").read_text(encoding="utf-8"))
_srows2 = list(csv.DictReader(open(root / "data/social_context.csv", encoding="utf-8")))
for _iid, _meta in _sctx["indicators"].items():
    check(_meta["spatial_support"] == "regional_context",
          f"{_iid}: social context must stay regional")
    check(set(_meta["latest"]) <= region_codes and len(_meta["latest"]) >= 13,
          f"{_iid}: latest keys are not (nearly) the 14 regions")
    check(not (set(_meta["latest"]) & panel_codes),
          f"{_iid}: regional social leaked into districts")
    _r = [r for r in _srows2 if r["indicator_id"] == _iid]
    check(_reg_by_id[_iid]["coverage"]["observations"] == len(_r),
          f"{_iid}: registry coverage stale")
    check(all(r["geography_code"] in region_codes for r in _r),
          f"{_iid}: context csv has non-region rows")
check("preschool_coverage_regional" in _sctx["indicators"]
      and "schools_regional" in _sctx["indicators"],
      "regional education context missing (schools/preschool are regional-only)")
check("/*SOCCTX_START*/let SOCCTX;/*SOCCTX_END*/" in _html and "data/social_context.json" in _html, "SOCCTX not lazy-loaded from data/social_context.json")
check('id="socregstats"' in _html and "drawSocContext" in _html,
      "regional social context table missing from Region sector")
check("Taʼlim" in _html and "Uy-joy va kommunal" in _html,
      "social grouped latest-statistics headers missing")
check((root / "docs/SIAT_SOCIAL_INVENTORY.md").exists(),
      "docs/SIAT_SOCIAL_INVENTORY.md missing")



# --- Phase 9.0 public finance ---
_fin = json.loads((root / "data/finance_context.json").read_text(encoding="utf-8"))
_frows = list(csv.DictReader(open(root / "data/finance_context.csv", encoding="utf-8")))
for _iid, _meta in _fin["indicators"].items():
    _r = [r for r in _frows if r["indicator_id"] == _iid]
    check(_reg_by_id[_iid]["coverage"]["observations"] == len(_r),
          f"{_iid}: registry coverage stale")
    check(_reg_by_id[_iid]["spatial_support"] == _meta["spatial_support"],
          f"{_iid}: registry/context spatial support mismatch")
    check("current prices" in _meta["unit"] or "%" in _meta["unit"],
          f"{_iid}: nominal finance series must be labelled current prices")
    if _meta["spatial_support"] == "regional_context":
        check(set(_meta["latest"]) == region_codes,
              f"{_iid}: latest keys are not exactly the 14 regions")
        check(not (set(_meta["latest"]) & panel_codes),
              f"{_iid}: regional finance leaked into districts")
        check(all(r["geography_code"] in region_codes for r in _r),
              f"{_iid}: finance csv has non-region rows")
        check({r["year"] for r in _r} == {"2018", "2023"},
              f"{_iid}: regional finance years must stay sparse as published")
    else:
        check(set(_meta["latest"]) == {"1700"},
              f"{_iid}: national finance must stay national")
# execution identity and derived shares recomputed from the csv
_fv = {(r["indicator_id"], r["geography_code"], r["year"]): float(r["value"])
       for r in _frows}
for _code in region_codes:
    for _yr in ("2018", "2023"):
        _rev = _fv[("local_budget_revenue_regional", _code, _yr)]
        _exp = _fv[("local_budget_expenditure_regional", _code, _yr)]
        _tr = _fv[("local_budget_transfers_regional", _code, _yr)]
        check(abs(_exp - _rev - _tr) < 0.01,
              f"{_code} {_yr}: transfer != expenditure - revenue")
        check(abs(_fv[("local_budget_own_coverage_regional", _code, _yr)]
                  - 100 * _rev / _exp) < 0.01,
              f"{_code} {_yr}: own-coverage share wrong")
        check(abs(_fv[("local_budget_transfer_share_regional", _code, _yr)]
                  - 100 * _tr / _exp) < 0.01,
              f"{_code} {_yr}: transfer share wrong")
check("local_budget_revenue_regional" in _fin["indicators"]
      and not any("district" in i and "budget" in i for i in ids),
      "district budget series must stay a documented gap, not invented")
check("/*FINCTX_START*/let FINCTX;/*FINCTX_END*/" in _html and "data/finance_context.json" in _html, "FINCTX not lazy-loaded from data/finance_context.json")
check('id="finregstats"' in _html and 'id="finnatstats"' in _html
      and "drawFinContext" in _html,
      "finance context tables missing (Region sector + Overview)")
check((root / "docs/PUBLIC_FINANCE_INVENTORY.md").exists(),
      "docs/PUBLIC_FINANCE_INVENTORY.md missing")

# --- Phase 9.1 Open Budget (participatory budgeting) ---
_ob = json.loads((root / "data/openbudget_context.json").read_text(encoding="utf-8"))
_obrows = list(csv.DictReader(open(root / "data/openbudget_context.csv", encoding="utf-8")))
for _iid, _meta in _ob["indicators"].items():
    _r = [r for r in _obrows if r["indicator_id"] == _iid]
    check(_reg_by_id[_iid]["coverage"]["observations"] == len(_r),
          f"{_iid}: registry coverage stale")
    check(_reg_by_id[_iid]["spatial_support"] == _meta["spatial_support"],
          f"{_iid}: registry/context spatial support mismatch")
    check(_reg_by_id[_iid]["quality_flag"] == "secondary",
          f"{_iid}: compilation must stay flagged secondary, not official")
    if "billion UZS" in _meta["unit"] or "UZS per capita" in _meta["unit"]:
        check("current prices" in _meta["unit"],
              f"{_iid}: nominal Open Budget series must be labelled current prices")
    if _meta["spatial_support"] == "regional_context":
        check(set(_meta["latest"]) == region_codes,
              f"{_iid}: latest keys are not exactly the 14 regions")
        check(not (set(_meta["latest"]) & panel_codes),
              f"{_iid}: regional Open Budget leaked into districts")
        check({r["period"] for r in _r} == {"2026-1"},
              f"{_iid}: regional Open Budget period must stay 2026-1")
    else:
        check(set(_meta["latest"]) == {"1700"},
              f"{_iid}: national Open Budget must stay national")
        check(set(_meta["series"]) == {"2023-1", "2023-2", "2024-1",
                                       "2024-2", "2025-1", "2025-2"},
              f"{_iid}: season series changed")
_obv = {(r["indicator_id"], r["geography_code"], r["period"]): float(r["value"])
        for r in _obrows}
for _per in ("2023-1", "2023-2", "2024-1", "2024-2", "2025-1", "2025-2"):
    check(abs(_obv[("openbudget_fund_utilisation_national", "1700", _per)]
              - 100 * _obv[("openbudget_winning_value_national", "1700", _per)]
              / _obv[("openbudget_funds_formed_national", "1700", _per)]) < 0.01,
          f"{_per}: fund utilisation wrong")
    check(_obv[("openbudget_rejected_national", "1700", _per)]
          < _obv[("openbudget_proposals_national", "1700", _per)],
          f"{_per}: rejected >= proposals")
check(abs(sum(_obv[("openbudget_funds_regional", c, "2026-1")]
              for c in region_codes) - 3274.2) < 0.15,
      "2026-1 regional funds do not sum to published total (rounding)")
check(not any("openbudget" in i and "district" in i for i in ids),
      "district Open Budget series must stay a documented gap, not invented")
check("allocated not executed" in
      _ob["indicators"]["openbudget_winning_value_national"]["unit"],
      "winning value must stay labelled allocation, not execution")
check("/*OBCTX_START*/let OBCTX;/*OBCTX_END*/" in _html and "data/openbudget_context.json" in _html, "OBCTX not lazy-loaded from data/openbudget_context.json")
check('id="obregstats"' in _html and 'id="obnatstats"' in _html
      and "drawOpenBudget" in _html,
      "Open Budget context tables missing (Region sector + Overview)")
check((root / "docs/OPEN_BUDGET_INVENTORY.md").exists(),
      "docs/OPEN_BUDGET_INVENTORY.md missing")

# --- Phase 10.0 demographic projections (modelled, not observed) ---
import math as _math
_proj = json.loads((root / "data/population_projections.json").read_text(encoding="utf-8"))
_prows = list(csv.DictReader(open(root / "data/population_projections.csv", encoding="utf-8")))
check(_proj["base_year"] == 2026 and _proj["years"] == list(range(2027, 2036)),
      "projection base/horizon changed")
check(set(_proj["districts"]) == panel_codes, "projection districts != 206 panel districts")
_panel_pop = {}
for _r in panel:
    if _r.get("population"):
        _panel_pop[(_r["soato_code"], int(_r["year"]))] = float(_r["population"])
check(max(y for _c, y in _panel_pop) <= 2026,
      "observed panel contains post-2026 population (projection spliced in?)")
_cw = json.loads((root / "data/admin_crosswalk.json").read_text(encoding="utf-8"))
_breaks = {k: set(v) for k, v in _cw["breaks_by_soato"].items()}
def _mlg(_s, _a, _b, _br=()):
    _v = [_math.log(_s[_y] / _s[_y - 1]) for _y in range(_a + 1, _b + 1)
          if _y in _s and _y - 1 in _s and _y not in _br]
    return sum(_v) / len(_v) if _v else None
_pop = {}
for (_c, _y), _v in _panel_pop.items():
    _pop.setdefault(_c, {})[_y] = _v
def _agg(_codes, _a, _b):
    return _mlg({y: sum(_pop[c][y] for c in _codes if y in _pop[c])
                 for y in range(_a, _b + 1)}, _a, _b)
_gnat = _agg(sorted(_pop), 2016, 2026)
_regs = {}
for _c in _pop:
    _regs.setdefault(_c[:4], []).append(_c)
_greg = {k: _agg(v, 2016, 2026) for k, v in _regs.items()}
for _c, _d in _proj["districts"].items():
    check(_d["base"] == _panel_pop[(_c, 2026)], f"{_c}: projection base != observed 2026")
    check(_d["break_flag"] == int(bool(_breaks.get(_c))), f"{_c}: break flag wrong")
    _start = 2016
    _lb = max([b for b in _breaks.get(_c, ()) if b <= 2026], default=None)
    if _lb and _lb > _start:
        _start = _lb
    check(_d["window_start"] == _start, f"{_c}: estimation window start wrong")
    _gd = _mlg(_pop[_c], _start, 2026, _breaks.get(_c, set()))
    if _gd is None:
        _gd = _greg[_c[:4]]
    _g = 0.5 * max(-0.02, min(0.04, _gd)) + 0.3 * _greg[_c[:4]] + 0.2 * _gnat
    check(abs(_d["g_pct"] - round(100 * _g, 3)) < 0.002, f"{_c}: central growth recompute mismatch")
    check(len(_d["series"]) == 9, f"{_c}: projection series length")
    for _i, _vals in enumerate(_d["series"]):
        check(_vals[0] <= _vals[1] <= _vals[2], f"{_c} {2027+_i}: band ordering")
        for _j, _delta in enumerate((-0.005, 0, 0.005)):
            _exp = round(_d["base"] * _math.exp((_g + _delta) * (_i + 1)) / 100) * 100
            check(abs(_vals[_j] - _exp) <= 100, f"{_c} {2027+_i}: projection recompute mismatch")
for _iid in ("population_projection_low", "population_projection_central",
             "population_projection_high"):
    _r = [r for r in _prows if r["indicator_id"] == _iid]
    check(len(_r) == 206 * 9, f"{_iid}: csv rows {len(_r)}")
    check(_reg_by_id[_iid]["coverage"]["observations"] == len(_r),
          f"{_iid}: registry coverage stale")
    check(_reg_by_id[_iid]["quality_flag"] == "modelled_projection",
          f"{_iid}: must stay flagged modelled_projection")
    check("not observed" in _reg_by_id[_iid]["unit"],
          f"{_iid}: unit must say not observed")
    check(all(2027 <= int(r["year"]) <= 2035 for r in _r),
          f"{_iid}: projection year outside 2027-2035")
check(_proj["base_total"] == sum(_panel_pop[(c, 2026)] for c in panel_codes),
      "projection base total mismatch")
for _y in ("2030", "2035"):
    _i = int(_y) - 2027
    for _j, _k in enumerate(("low", "central", "high")):
        check(_proj["national_totals"][_y][_k] ==
              sum(d["series"][_i][_j] for d in _proj["districts"].values()),
              f"national {_y} {_k} total mismatch")
_bt = {(b["train_base_year"], b["target_year"]): b for b in _proj["backtests"]}
check((2021, 2026) in _bt and _bt[(2021, 2026)]["mape_pct"] < 3
      and _bt[(2021, 2026)]["band_coverage_pct"] > 50,
      "backtest 2021->2026 missing or implausible")
check("/*PROJ_START*/let PROJ;/*PROJ_END*/" in _html and "data/population_projections.json" in _html, "PROJ not lazy-loaded from data/population_projections.json")
check('id="projstats"' in _html and "drawProjections" in _html
      and 'stroke-dasharray","6 4"' in _html and "fill-opacity" in _html,
      "projection table/dashed line/band missing from Overview")
check(_html.find('let pts=rows.filter') < _html.find('stroke-dasharray","6 4"')
      < _html.find('function drawEnv'),
      "projection band/dashed line not inside population chart code")
check((root / "docs/PROJECTIONS.md").exists(), "docs/PROJECTIONS.md missing")

# --- Phase 10.1 inequality (derived; district != household inequality) ---
_ineq = json.loads((root / "data/inequality.json").read_text(encoding="utf-8"))
_irows = list(csv.DictReader(open(root / "data/inequality.csv", encoding="utf-8")))
check(_ineq["phase"] == "10.1" and "not household" in _ineq["note"],
      "inequality note must state district != household inequality")
check(len(_ineq["indicators"]) == 13, "inequality indicator set changed")
for _r in _irows:
    for _k in ("gini_weighted", "gini_unweighted"):
        check(_r[_k] == "" or 0 <= float(_r[_k]) < 1,
              f"{_r['indicator_id']} {_r['year']}: {_k} out of [0,1)")
    if _r["geography"] == "national":
        check(abs(float(_r["theil_between"]) + float(_r["theil_within"])
                  - float(_r["theil_weighted"])) <= 2e-6,
              f"{_r['indicator_id']} {_r['year']}: Theil decomposition "
              "between+within != total")
        check(_r["geography_code"] == "1700", "national inequality code")
    else:
        check(_r["geography_code"] in region_codes,
              f"{_r['indicator_id']}: inequality region code unknown")
        check(_r["theil_between"] == "",
              "between-region Theil must be national-only")
    if _r["p90_p10"]:
        check(float(_r["p90_p10"]) >= 1,
              f"{_r['indicator_id']} {_r['year']}: p90/p10 < 1")
    check(float(_r["max_value"]) >= float(_r["min_value"]),
          f"{_r['indicator_id']} {_r['year']}: max < min")
# independent recomputation, latest year per indicator (national + region)
_env_vals = {}
for _r in csv.DictReader(open(root / "data/environment_official.csv",
                              encoding="utf-8")):
    if _r["indicator_id"] in ("sewage_share", "gas_share") and \
            _r["spatial_support"] == "district_measured":
        _env_vals.setdefault(_r["indicator_id"], {}).setdefault(
            int(_r["year"]), {})[_r["geography_code"]] = float(_r["value"])
def _gini_w(_pairs):
    _pairs = sorted(_pairs)
    _W = sum(w for _, w in _pairs)
    _S = sum(x * w for x, w in _pairs)
    _cum = _num = 0.0
    for _x, _w in _pairs:
        _cum += _w
        _num += _w * _x * (2 * _cum - _w)
    return _num / (_W * _S) - 1
for _iid, _s in _ineq["indicators"].items():
    _y = _s["latest_year"]
    if _iid in _env_vals:
        _d = _env_vals[_iid][_y]
    elif _iid == "industry_pc":
        _d = {r["soato_code"]: float(r["industry_output"]) * 1e6 /
              float(r["population"]) for r in panel
              if int(r["year"]) == _y and r["industry_output"]
              and r["population"]}
    else:
        _d = {r["soato_code"]: float(r[_iid]) for r in panel
              if int(r["year"]) == _y and r.get(_iid)}
    check(len(_d) == _s["national"]["n_districts"],
          f"{_iid}: latest n mismatch")
    _pairs = [(x, _panel_pop[(c, _y)]) for c, x in _d.items()
              if (c, _y) in _panel_pop]
    check(abs(_gini_w(_pairs) - _s["national"]["gini_weighted"]) < 1e-6,
          f"{_iid}: national weighted Gini recompute mismatch")
    _mu = sum(x * w for x, w in _pairs) / sum(w for _, w in _pairs)
    _cv = _math.sqrt(sum(w * (x - _mu) ** 2 for x, w in _pairs) /
                     sum(w for _, w in _pairs)) / _mu
    check(abs(_cv - _s["national"]["cv_weighted"]) < 1e-6,
          f"{_iid}: national weighted CV recompute mismatch")
    _rc = "1735"
    _rpairs = [(x, _panel_pop[(c, _y)]) for c, x in _d.items()
               if c[:4] == _rc and (c, _y) in _panel_pop]
    if _rpairs:
        check(abs(_gini_w(_rpairs)
                  - _s["regions"][_rc]["gini_weighted"]) < 1e-6,
              f"{_iid}: Karakalpakstan weighted Gini recompute mismatch")
    check(set(_s["regions"]) == region_codes,
          f"{_iid}: inequality regions != 14")
    _conv = _ineq["convergence"][_iid]
    check(_conv["beta_excluding_breaks"]["n"]
          <= _conv["beta_including_breaks"]["n"],
          f"{_iid}: beta break-exclusion n ordering")
    check(_conv["gini_weighted_latest"] == _s["national"]["gini_weighted"],
          f"{_iid}: convergence latest Gini mismatch")
for _iid in ("inequality_gini_weighted", "inequality_cv_weighted",
             "inequality_p90_p10", "inequality_theil_between_share",
             "inequality_beta_convergence"):
    check(_iid in _reg_by_id, f"{_iid} missing from registry")
    if _iid in _reg_by_id:
        check(_reg_by_id[_iid]["quality_flag"] == "derived",
              f"{_iid}: must stay flagged derived")
        check(_reg_by_id[_iid]["coverage"]["observations"] == len(_irows),
              f"{_iid}: registry coverage stale")
        check("not household" in _reg_by_id[_iid]["source"],
              f"{_iid}: source must state district != household")
check("/*INEQ_START*/let INEQ;/*INEQ_END*/" in _html and "data/inequality.json" in _html, "INEQ not lazy-loaded from data/inequality.json")
check('id="ineqstats"' in _html and 'id="ineqchart"' in _html
      and "drawInequality" in _html,
      "inequality table/chart missing from Region sector")
check("uy xöjaliklari tengsizligi emas" in _html,
      "district != household note missing from UI")
check((root / "docs/INEQUALITY.md").exists(), "docs/INEQUALITY.md missing")


# --- Phase 10.2 benchmarking (derived; rank 1 = highest, observed only) ---
_bench = json.loads((root / "data/benchmarking.json").read_text(encoding="utf-8"))
_brows = list(csv.DictReader(open(root / "data/benchmarking.csv", encoding="utf-8")))
check(_bench["phase"] == "10.2" and "missing stays missing" in _bench["note"],
      "benchmarking note must state missing stays missing")
check(_bench["records"] == len(_brows), "benchmarking records stale")
check(sum(g["n"] for g in _bench["peer_groups"].values()) == universe,
      "peer groups do not sum to district universe")
_peer_of = {}
for _g, _gd in _bench["peer_groups"].items():
    check(_gd["n"] == len(_gd["districts"]), f"peer group {_g} n mismatch")
    for _c in _gd["districts"]:
        check(_c not in _peer_of, f"{_c} in two peer groups")
        _peer_of[_c] = _g
check(len(_peer_of) == universe, "peer membership incomplete")
# independent recomputation of every CSV row from the panel
_bvals, _bwts, _blatest = {}, {"population": {}, "employed": {}}, {}
for _r in panel:
    _y, _c = int(_r["year"]), _r["soato_code"]
    for _k in _bench["indicators"]:
        if _r[_k] != "":
            _bvals.setdefault((_k, _y), {})[_c] = float(_r[_k])
            _blatest[(_k, _c)] = max(_blatest.get((_k, _c), 0), _y)
    for _w in _bwts:
        if _r[_w] != "":
            _bwts[_w].setdefault(_y, {})[_c] = float(_r[_w])
check(len(_brows) == len(_blatest), "benchmarking row count != latest cells")
def _bavg(_k, _y, _codes):
    _d = _bvals[(_k, _y)]
    _obs = [_c for _c in _codes if _c in _d]
    _simple = sum(_d[_c] for _c in _obs) / len(_obs)
    _w = _bench["indicators"][_k]["weight_method"]
    if _w == "none":
        return _simple, _simple
    _pairs = [(_d[_c], _bwts[_w][_y][_c]) for _c in _obs
              if _bwts[_w].get(_y, {}).get(_c, 0) > 0]
    return (sum(_x * _wt for _x, _wt in _pairs) / sum(_wt for _, _wt in _pairs),
            _simple)
import statistics as _stats
_all_codes = sorted({r["soato_code"] for r in panel})
for _r in _brows:
    _k, _c, _y = _r["indicator_id"], _r["soato_code"], int(_r["year"])
    check(_blatest.get((_k, _c)) == _y, f"{_k} {_c}: not latest year")
    _d = _bvals[(_k, _y)]
    _v = _d[_c]
    check(abs(float(_r["value"]) - _v) < 1e-6, f"{_k} {_c}: value mismatch")
    check(int(_r["rank"]) == 1 + sum(1 for _x in _d.values() if _x > _v),
          f"{_k} {_c}: rank recompute mismatch")
    check(int(_r["n_districts"]) == len(_d), f"{_k} {_c}: n mismatch")
    _below = sum(1 for _x in _d.values() if _x < _v)
    _ties = sum(1 for _x in _d.values() if _x == _v)
    _pct = 100 * (_below + 0.5 * (_ties - 1)) / max(1, len(_d) - 1)
    check(abs(float(_r["percentile"]) - _pct) < 0.01,
          f"{_k} {_c}: percentile recompute mismatch")
    _reg, _reg_s = _bavg(_k, _y, [_x for _x in _all_codes if _x[:4] == _c[:4]])
    _nat, _nat_s = _bavg(_k, _y, _all_codes)
    for _field, _exp in (("region_average", _reg),
                         ("region_simple_mean", _reg_s),
                         ("national_average", _nat),
                         ("national_simple_mean", _nat_s)):
        check(abs(float(_r[_field]) - _exp) <= 1e-4 * max(1, abs(_exp)),
              f"{_k} {_c}: {_field} recompute mismatch")
    if _nat > 0 and _v >= 0:
        check(abs(float(_r["index_national_100"]) - 100 * _v / _nat) < 1e-3,
              f"{_k} {_c}: index recompute mismatch")
    else:
        check(_r["index_national_100"] == "",
              f"{_k} {_c}: index must be empty when not meaningful")
    check(_r["peer_group"] == _peer_of[_c], f"{_c}: peer group mismatch")
    _pv = [_d[_x] for _x in _bench["peer_groups"][_peer_of[_c]]["districts"]
           if _x in _d]
    check(int(_r["peer_n"]) == len(_pv)
          and abs(float(_r["peer_median"]) - _stats.median(_pv)) < 1e-6,
          f"{_k} {_c}: peer median recompute mismatch")
    check(_r["weight_method"] == _bench["indicators"][_k]["weight_method"]
          and _r["polarity"] == _bench["indicators"][_k]["polarity"],
          f"{_k}: weight/polarity mismatch")
for _iid in ("benchmark_rank", "benchmark_percentile",
             "benchmark_index_national", "benchmark_region_average",
             "benchmark_peer_median"):
    check(_iid in _reg_by_id, f"{_iid} missing from registry")
    if _iid in _reg_by_id:
        check(_reg_by_id[_iid]["quality_flag"] == "derived",
              f"{_iid}: must stay flagged derived")
        check(_reg_by_id[_iid]["coverage"]["observations"] == len(_brows),
              f"{_iid}: registry coverage stale")
check("/*BENCH_START*/let BENCH;/*BENCH_END*/" in _html and "data/benchmarking.json" in _html and "peer_groups" in _html, "BENCH not lazy-loaded from data/benchmarking.json")
check('id="benchnote"' in _html and "benchLine" in _html
      and 'className="bench"' in _html,
      "benchmark context line/note missing from Overview")
check((root / "docs/BENCHMARKING.md").exists(), "docs/BENCHMARKING.md missing")

# --- Phase 10.3 composite (relative percentile index, confirmed equal weights) ---
_comp = json.loads((root / "data/composite.json").read_text(encoding="utf-8"))
_crows = list(csv.DictReader(open(root / "data/composite.csv", encoding="utf-8")))
check(_comp["phase"] == "10.3" and _comp["weights_provisional"] is False,
      "composite weights confirmed 2026-12-23: provisional flag must be off")
check("not welfare" in _comp["note"] and "never imputed" in _comp["note"]
      and "never replaces" in _comp["note"],
      "composite note must state relative/not welfare/no imputation")
check(abs(sum(_comp["base_weights"].values()) - 1) < 1e-9
      and all(abs(w - 0.25) < 1e-9 for w in _comp["base_weights"].values()),
      "composite base weights must be equal domains summing to 1")
check(len(_crows) == universe and _comp["n_scored"] ==
      sum(1 for r in _crows if r["composite_score"] != ""),
      "composite row/scored count mismatch")
check(sum(len(d["components"]) for d in _comp["domains"].values()) == 18
      and len(_comp["components"]) == 18, "composite must have 18 components")
# independent recomputation from published sources
_env_rows = list(csv.DictReader(open(root / "data/environment_official.csv",
                                     encoding="utf-8")))
_sat_rows = list(csv.DictReader(open(root / "data/environment_satellite.csv",
                                     encoding="utf-8")))
_pm_rows = list(csv.DictReader(open(root / "data/pm25_district_2015_2024.csv",
                                    encoding="utf-8")))
def _craw(_cid, _meta):
    if _meta["source"] == "panel":
        return {r["soato_code"]: float(r[_cid]) for r in panel
                if int(r["year"]) == 2025 and r[_cid] != ""}
    if _meta["source"] == "env_official":
        return {r["geography_code"]: float(r["value"]) for r in _env_rows
                if r["indicator_id"] == _cid and int(r["year"]) == 2025}
    if _meta["source"] == "satellite":
        return {r["district_code"]: float(r["value"]) for r in _sat_rows
                if r["indicator_id"] == _cid
                and "+" not in r["district_code"] and r["value"] != ""}
    return {r["district_code"]: float(r["pm25_population_weighted_ugm3"])
            for r in _pm_rows if int(r["year"]) == 2024
            and "+" not in r["district_code"]}
_cscore = {}
for _cid, _meta in _comp["components"].items():
    _vals = _craw(_cid, _meta)
    check(len(_vals) == _meta["n_districts"],
          f"{_cid}: composite coverage mismatch")
    _sorted = sorted(_vals.values())
    for _c, _v in _vals.items():
        _below = sum(1 for _x in _sorted if _x < _v)
        _ties = sum(1 for _x in _sorted if _x == _v)
        _pct = 100 * (_below + 0.5 * (_ties - 1)) / (len(_sorted) - 1)
        _cscore.setdefault(_cid, {})[_c] = (
            _pct if _meta["polarity"] > 0 else 100 - _pct)
import math as _math
_cdom = {}
for _d, _dd in _comp["domains"].items():
    _need = _math.ceil(len(_dd["components"]) / 2)
    for _c in _all_codes:
        _got = [_cscore[_cid][_c] for _cid in _dd["components"]
                if _c in _cscore[_cid]]
        _cdom.setdefault(_d, {})[_c] = (
            sum(_got) / len(_got) if len(_got) >= _need else None)
def _ccomposite(_weights):
    _out = {}
    for _c in _all_codes:
        _present = [_d for _d in _comp["domains"]
                    if _cdom[_d][_c] is not None and _weights[_d] > 0]
        _ncomp = sum(1 for _cid in _comp["components"]
                     if _c in _cscore[_cid])
        if len(_present) < 3 or _ncomp < 14:
            _out[_c] = None
        else:
            _w = sum(_weights[_d] for _d in _present)
            _out[_c] = sum(_weights[_d] * _cdom[_d][_c]
                           for _d in _present) / _w
    return _out
def _cranks(_scores):
    _obs = [x for x in _scores.values() if x is not None]
    return {c: (None if x is None else 1 + sum(1 for y in _obs if y > x))
            for c, x in _scores.items()}
_cbase = _ccomposite(_comp["base_weights"])
_cbase_rank = _cranks(_cbase)
_cscen = {s: _ccomposite(v["weights"])
          for s, v in _comp["sensitivity"].items()}
_cscen_rank = {s: _cranks(v) for s, v in _cscen.items()}
def _spearman(_a, _b):
    _pairs = [(_a[c], _b[c]) for c in _a
              if _a[c] is not None and _b[c] is not None]
    _n = len(_pairs)
    def _rk(_vals):
        _order = sorted(range(_n), key=lambda i: _vals[i])
        _r = [0.0] * _n; _i = 0
        while _i < _n:
            _j = _i
            while _j + 1 < _n and _vals[_order[_j + 1]] == _vals[_order[_i]]:
                _j += 1
            for _k in range(_i, _j + 1):
                _r[_order[_k]] = (_i + _j) / 2 + 1
            _i = _j + 1
        return _r
    _ra, _rb = _rk([p[0] for p in _pairs]), _rk([p[1] for p in _pairs])
    _ma, _mb = sum(_ra) / _n, sum(_rb) / _n
    return (sum((x - _ma) * (y - _mb) for x, y in zip(_ra, _rb)) /
            _math.sqrt(sum((x - _ma) ** 2 for x in _ra) *
                       sum((y - _mb) ** 2 for y in _rb)))
for _s, _v in _comp["sensitivity"].items():
    check(abs(_spearman(_cbase, _cscen[_s]) -
              _v["spearman_vs_baseline"]) < 1e-3,
          f"{_s}: spearman recompute mismatch")
    check(_v["n_scored"] == sum(1 for x in _cscen[_s].values()
                                if x is not None),
          f"{_s}: scored count mismatch")
for _r in _crows:
    _c = _r["soato_code"]
    check((_r["composite_score"] == "") == (_cbase[_c] is None),
          f"{_c}: composite scored/missing mismatch")
    if _cbase[_c] is not None:
        check(abs(float(_r["composite_score"]) - _cbase[_c]) < 1e-3
              and int(_r["composite_rank"]) == _cbase_rank[_c],
              f"{_c}: composite score/rank recompute mismatch")
    for _d in _comp["domains"]:
        _exp = _cdom[_d][_c]
        check((_r[f"domain_{_d}"] == "") == (_exp is None),
              f"{_c} {_d}: domain missing mismatch")
        if _exp is not None:
            check(abs(float(_r[f"domain_{_d}"]) - _exp) < 1e-3,
                  f"{_c} {_d}: domain recompute mismatch")
    for _s in _comp["sensitivity"]:
        _exp = _cscen_rank[_s][_c]
        check((_r[f"rank_{_s}"] == "") == (_exp is None)
              and (_exp is None or int(_r[f"rank_{_s}"]) == _exp),
              f"{_c} {_s}: scenario rank recompute mismatch")
    _allr = [_cbase_rank[_c]] + [_cscen_rank[_s][_c]
                                 for _s in _comp["sensitivity"]
                                 if _cscen_rank[_s][_c] is not None]
    check(int(_r["rank_min_sensitivity"]) == min(_allr)
          and int(_r["rank_max_sensitivity"]) == max(_allr),
          f"{_c}: rank range recompute mismatch")
    for _cid in _comp["components"]:
        _exp = _cscore[_cid].get(_c)
        check((_r[f"pct_{_cid}"] == "") == (_exp is None),
              f"{_c} {_cid}: component missing mismatch (no imputation)")
        if _exp is not None:
            check(abs(float(_r[f"pct_{_cid}"]) - _exp) < 1e-3,
                  f"{_c} {_cid}: component percentile mismatch")
# Namangan combined group: environment domain missing, never duplicated
_nam = [r for r in _crows if r["domains_present"] == "3"]
check(len(_nam) == 2 and all(r["domain_environment"] == ""
                             and r["components_present"] == "15"
                             for r in _nam),
      "exactly the Namangan pair must lack the environment domain")
for _iid in ("composite_development_score", "composite_development_rank",
             "composite_domain_economy_work", "composite_domain_health",
             "composite_domain_housing_utilities",
             "composite_domain_environment",
             "composite_rank_range_sensitivity"):
    check(_iid in _reg_by_id, f"{_iid} missing from registry")
    if _iid in _reg_by_id:
        check(_reg_by_id[_iid]["quality_flag"] == "derived"
              and "equal domain weights" in _reg_by_id[_iid]["source"]
              and "not welfare" in _reg_by_id[_iid]["source"],
              f"{_iid}: registry must flag derived/equal-weights/not welfare")
        check(_reg_by_id[_iid]["coverage"]["observations"] ==
              _comp["n_scored"], f"{_iid}: registry coverage stale")
check("/*COMP_START*/let COMP;/*COMP_END*/" in _html and "data/composite.json" in _html, "COMP not lazy-loaded from data/composite.json")
check('id="compblock"' in _html and "drawComposite" in _html
      and 'id="compnote"' in _html,
      "composite block/note missing from Overview")
check("farovonlik ölçovi emas" in _html
      and "indeks ularni almaştirmaydi" in _html,
      "composite relative/not-replacing note missing from UI")
check((root / "docs/COMPOSITE.md").exists(), "docs/COMPOSITE.md missing")


# --- Phase 11.0 thematic maps catalogue ---
_them = json.loads((root / "data/thematic_maps.json").read_text(encoding="utf-8"))
check("/*THEMATIC_START*/let THEMATIC;/*THEMATIC_END*/" in _map_html and "data/thematic_maps.json" in _map_html, "THEMATIC not lazy-loaded from data/thematic_maps.json")
_them_ids = [i["id"] for i in _them["indicators"]]
check(len(_them_ids) == len(set(_them_ids)), "duplicate thematic indicator")
check(sorted(_them_ids + _them["environment_indicator_ids"]
             + _them["excluded_registry_ids"]) == sorted(ids),
      "thematic catalogue + environmental + excluded != registry")
_reg_by_id = {i["indicator_id"]: i for i in reg["indicators"]}
for _ind in _them["indicators"]:
    _r = _reg_by_id[_ind["id"]]
    check(_ind["spatial_support"] == _r["spatial_support"]
          and _ind["unit"] == _r["unit"] and _ind["theme"] == _r["theme"],
          f"{_ind['id']}: thematic metadata differs from registry")
    if _ind["kind"] == "panel":
        _years = sorted({int(r["year"]) for r in panel if r[_ind["id"]].strip() != ""})
        check(_ind["years"] == _years, f"{_ind['id']}: panel years stale")
        check("values" not in _ind, f"{_ind['id']}: panel values must stay lazy")
    if _ind["spatial_support"] == "regional_context":
        check(set(_ind["values"]) <= region_codes,
              f"{_ind['id']}: regional values keyed by non-region")
    if _ind["spatial_support"] == "national_context":
        check(set(_ind["values"]) == {"1700"},
              f"{_ind['id']}: national values must be keyed 1700 only")
# context values exact vs context CSVs
import csv as _csv
_ctx = {}
for _fn in ("economy_context", "social_context", "finance_context",
            "openbudget_context"):
    with open(root / f"data/{_fn}.csv", encoding="utf-8", newline="") as _f:
        for _row in _csv.DictReader(_f):
            _ctx[(_row["indicator_id"], _row["geography_code"],
                  _row.get("period") or _row["year"])] = float(_row["value"])
with open(root / "data/historical_context.csv", encoding="utf-8", newline="") as _f:
    for _row in _csv.DictReader(_f):
        _ctx[(_row["indicator_id"], "1700", _row["year"])] = float(_row["value"])
for _ind in _them["indicators"]:
    if _ind["kind"] != "context" or _ind["id"] == "population_projection_central":
        continue
    for _code, _series in _ind["values"].items():
        for _y, _v in zip(_ind["years"], _series):
            if _v is not None:
                check(_ctx.get((_ind["id"], _code, str(_y))) == _v,
                      f"{_ind['id']} {_code} {_y}: context value differs from CSV")
# composite + projection spot integrity
_comp11 = json.loads((root / "data/composite.json").read_text(encoding="utf-8"))
_score = next(i for i in _them["indicators"]
              if i["id"] == "composite_development_score")
check(all(_score["values"][c] == d["score"]
          for c, d in _comp11["districts"].items()),
      "composite score map values differ from composite.json")
_pals = [tuple(v) for v in _them["palettes"].values()]
check(len(_pals) == len(set(_pals)) == len(_them_ids),
      "thematic palettes must be distinct per indicator")
for _token in ('id="classification"', 'id="cb"', 'id="fixedbreaks"',
               'id="play"', 'id="yearslider"', 'id="exportpng"',
               'id="exportcsv"', 'id="tashkent-inset"', "jenksBreaks",
               "loadPanel", "renderInset", "projectPaths"):
    check(_token in _map_html, f"map.html missing Phase 11.0 token {_token}")
check((root / "docs/THEMATIC_MAPS.md").exists(), "docs/THEMATIC_MAPS.md missing")


# --- Phase 11.1 Ochiq Mahalla integration (district -> mahalla index) ---
_mah = json.loads((root / "data/mahalla_index.json").read_text(encoding="utf-8"))
with open(root / "data/mahalla_index.csv", encoding="utf-8", newline="") as _f:
    _mah_rows = list(csv.DictReader(_f))
check(_mah["total_mahallas"] == 9471 and len(_mah_rows) == 9471,
      "mahalla index must hold 9,471 mahallas")
check(_mah["district_groups"] == 205 and len(_mah["groups"]) == 205,
      "mahalla index must hold 205 district groups")
check(sum(g["count"] for g in _mah["groups"].values()) == 9471,
      "mahalla group counts do not sum to 9,471")
_mah_ids = [m[0] for g in _mah["groups"].values() for m in g["mahallas"]]
check(len(_mah_ids) == len(set(_mah_ids)) == 9471,
      "every mahalla must belong to exactly one district group")
check(all(m[1].strip() for g in _mah["groups"].values() for m in g["mahallas"]),
      "mahalla names must be non-empty")
_combined = "1714401+1714212"
check(_mah["combined_group"] == _combined
      and _mah["groups"][_combined]["count"] == 168
      and "1714401" not in _mah["groups"] and "1714212" not in _mah["groups"],
      "Namangan combined mahalla group must stay combined (168), never split")
check(set(_mah["groups"]) - {_combined} == panel_codes - {"1714401", "1714212"},
      "mahalla district groups differ from panel districts")
for _code, _g in _mah["groups"].items():
    check(_g["count"] == len(_g["mahallas"]),
          f"{_code}: mahalla count != list length")
    check(_g["pm25_2024_min"] <= _g["pm25_2024_max"],
          f"{_code}: PM2.5 range inverted")
    if _g["vegetation_2025_min_pct"] is not None:
        check(_g["vegetation_2025_min_pct"] <= _g["vegetation_2025_max_pct"],
              f"{_code}: vegetation range inverted")
_csv_by_id = {int(r["mahalla_id"]): r for r in _mah_rows}
check(set(_csv_by_id) == set(_mah_ids), "mahalla CSV ids differ from JSON")
for _code, _g in _mah["groups"].items():
    _pm = [float(_csv_by_id[m[0]]["pm25_2024_ugm3_modelled"])
           for m in _g["mahallas"]]
    check(abs(min(_pm) - _g["pm25_2024_min"]) < 0.011
          and abs(max(_pm) - _g["pm25_2024_max"]) < 0.011,
          f"{_code}: PM2.5 range differs from CSV values")
    check(all(_csv_by_id[m[0]]["district_code"] == _code
              and _csv_by_id[m[0]]["mahalla_name"] == m[1]
              for m in _g["mahallas"]),
          f"{_code}: CSV district/name differs from JSON")
check(all(r["profile_url"] == "https://ochiq-mahalla.fly.dev/mahalla/"
          + r["mahalla_id"] for r in _mah_rows),
      "mahalla profile URLs must follow the verified deep-link pattern")
check("predate the 2025 mergers" in _mah["source"]
      and "modelled" in _mah["source"],
      "mahalla source note must state boundary vintage and modelled ranges")
_mmah = re.search(r"/\*MAHALLA_START\*/const MAHALLA=(.*);/\*MAHALLA_END\*/",
                  index_html, re.S)
check(_mmah is not None, "embedded MAHALLA summary missing from index.html")
if _mmah:
    _emb = json.loads(_mmah.group(1))
    check(_emb["total"] == 9471 and _emb["combined"] == _combined
          and _emb["site"] == "https://ochiq-mahalla.fly.dev",
          "embedded MAHALLA header mismatch")
    check(set(_emb["districts"]) == set(_mah["groups"]),
          "embedded MAHALLA groups differ from index file")
    for _code, _g in _mah["groups"].items():
        check(_emb["districts"][_code] == [_g["count"], _g["pm25_2024_min"],
              _g["pm25_2024_max"], _g["vegetation_2025_min_pct"],
              _g["vegetation_2025_max_pct"]],
              f"{_code}: embedded MAHALLA summary differs from index file")
for _token in ('id="mahallablock"', 'id="mahallasearch"', 'id="mahallalist"',
               "drawMahallas", "mahallaGroup", "data/mahalla_index.json",
               "/mahalla/", "1714401+1714212"):
    check(_token in index_html, f"index.html missing Phase 11.1 token {_token}")
check("ochiq-mahalla.fly.dev/tuman" not in index_html
      and 'ochiq-mahalla.fly.dev/mahalla"' not in index_html,
      "retired Ochiq Mahalla pages must not be linked")
check("mahalla_count" in ids, "mahalla_count missing from registry")
check("mahalla_count" in _them["excluded_registry_ids"],
      "mahalla_count must stay excluded from thematic catalogue")
check((root / "docs/MAHALLA_INTEGRATION.md").exists(),
      "docs/MAHALLA_INTEGRATION.md missing")

# --- Phase 12.0 research data centre: manifest/codebook/workbook vs files ---
import hashlib as _hashlib
_man = json.loads((root / "data/data_manifest.json").read_text(encoding="utf-8"))
check(_man["indicators"] == len(ids), "manifest indicator count != registry")
check(len(_man["datasets"]) >= 20, "manifest catalogue too small")
_pending = set(_man["workflow_pending_cp"])
for _ds in _man["datasets"]:
    check(set(_ds["names"]) == {"uz", "cy", "en", "ru", "kaa"} and all(_ds["names"].values()),
          f"dataset {_ds['dataset_id']} missing five-language names")
    check(bool(_ds["licence"]) and bool(_ds["source"]) and bool(_ds["geography"]),
          f"dataset {_ds['dataset_id']} missing source/licence/geography")
    for _f in _ds["files"]:
        _p = root / _f["path"]
        if _f.get("generated_in_ci"):
            check(_f["sha256"] is None, f"{_f['path']} CI-generated must carry no local checksum")
            continue
        check(_p.exists(), f"manifest file missing: {_f['path']}")
        if not _p.exists():
            continue
        if _f["path"] == "data/data_manifest.json":
            check(_f["bytes"] is None and _f["sha256"] is None
                  and "Self-reference" in _f.get("note", ""),
                  "manifest self-entry must null bytes/sha256 with note")
        else:
            check(_f["bytes"] == _p.stat().st_size, f"{_f['path']} size stale in manifest")
            check(_f["sha256"] == _hashlib.sha256(_p.read_bytes()).hexdigest(),
                  f"{_f['path']} sha256 stale in manifest")
        if _f["path"].endswith(".csv"):
            with open(_p, encoding="utf-8", newline="") as _fh:
                check(_f["rows"] == sum(1 for _ in _fh) - 1,
                      f"{_f['path']} row count stale in manifest")
        check((_f["path"] in _pending) == (not _f["deployed_as_file"]),
              f"{_f['path']} pending-deploy flag inconsistent with workflow list")
check(not any("SIAT_long" in f["path"] for ds in _man["datasets"]
              for f in ds["files"]),
      "SIAT_long.csv must not be listed as a manifest download (404)")
check("SIAT_long" not in json.dumps(_man["excluded"]),
      "SIAT_long.csv must not appear in manifest excluded downloads")
check(all(f["deployed_as_file"] for ds in _man["datasets"] for f in ds["files"]),
      "every manifest file must be deployed (staging reconciled)")
check(all(ds["documentation"].startswith(
        "https://github.com/Sobirbe/ochiq-tuman/blob/main/docs/")
      for ds in _man["datasets"]),
      "manifest documentation must link the repository, not unstaged docs/")
check("carve-out" in _man["licence"] and "not CC BY" in _man["licence"],
      "manifest licence must state carve-outs")
_lic = (root / "LICENSE-DATA.md").read_text(encoding="utf-8")
for _tok in ("Carve-outs", "not** a CC BY licence", "Attribution is not a licence",
             "IMRS/HSE Atlas", "SIAT"):
    check(_tok in _lic, f"LICENSE-DATA.md carve-out missing: {_tok}")
check("Data: CC BY 4.0;" not in (root / "scripts/build_static_pages.py").read_text(encoding="utf-8"),
      "static pages must not claim blanket Data CC BY")
for _fn in ("index.html", "language.js"):
    _txt = (root / _fn).read_text(encoding="utf-8")
    check(not re.search(r"(?<![\w/.-])docs/[A-Z_]+\.md", _txt),
          f"{_fn}: unstaged docs/ citation would 404; use blob URL")
check("Ochiq Tuman project (2026)" in _man["citation"], "manifest citation missing")
_cb = json.loads((root / "data/codebook.json").read_text(encoding="utf-8"))
check([c["indicator_id"] for c in _cb["codebook"]] == ids,
      "codebook indicator order/set != registry")
check(all(c["definition_status"].startswith("drafted")
          and "native review pending" in c["definition_status"]
          for c in _cb["codebook"]),
      "codebook definitions must stay honestly flagged drafted/native-review-pending (Phase 13.1)")
with open(root / "data/codebook.csv", encoding="utf-8", newline="") as _fh:
    check(sum(1 for _ in _fh) - 1 == len(ids), "codebook.csv rows != registry")
try:
    import openpyxl as _oxl
    _wb = _oxl.load_workbook(root / "data/ochiq_tuman.xlsx", read_only=True)
    check(_wb.sheetnames == ["README", "codebook", "panel", "dictionary",
                             "economy_context", "social_context", "finance_context",
                             "openbudget_context", "historical_context", "composite"],
          f"workbook sheets changed: {_wb.sheetnames}")
    check(_wb["panel"].max_row == len(panel) + 1, "workbook panel rows != panel CSV")
    check(_wb["codebook"].max_row == len(ids) + 1, "workbook codebook rows != registry")
except ImportError:
    print("note: openpyxl not found, workbook check skipped")
_idx = (root / "index.html").read_text(encoding="utf-8")
for _tok in ('id="datacentre"', 'id="dcsearch"', 'id="dcformat"', 'id="cbsearch"',
             "data/data_manifest.json", "Research data centre"):
    check(_tok in _idx, f"data centre UI token missing: {_tok}")
check((root / "docs/DATA_CENTRE.md").exists(), "docs/DATA_CENTRE.md missing")
_dc_doc = (root / "docs/DATA_CENTRE.md").read_text(encoding="utf-8")
for _p in _man["workflow_pending_cp"]:
    check(_p in _dc_doc, f"workflow cp list in DATA_CENTRE.md missing {_p}")

# --- Phase 12.1 research tools: UI tokens, five-language strings, recomputed examples ---
for _tok in ('id="rtinda"', 'id="rtindb"', 'id="rtyear"', 'id="rtlog"',
             'id="rtstats"', 'id="rtcorr"', 'id="rtscatter"', 'id="rtcaveat"',
             'id="rtexpinds"', 'id="rtdlpanel"', 'id="rtdlcodebook"',
             'id="rtd1"', 'id="rtd4"', 'id="rtdlcompare"',
             "data/SIAT_panel.csv", "Research tools",
             "# Ochiq Tuman research tools export",
             "Missing values are empty, never zero",
             "definitions drafted in five languages (Phase 13.1, native review pending)"):
    check(_tok in _idx, f"research tools token missing: {_tok}")
for _lang in ("en:{", "uz:{", "cy:{", "ru:{", "kaa:{"):
    check(_lang in _idx, f"research tools language block missing: {_lang}")
for _frag in ("ecological (district-level) correlation",
              "ekologik (tuman darajasidagi) korrelyatsiya",
              "экологическая (районная) корреляция",
              "ekologiyalıq (rayon dárejesindegi) korrelyaciya",
              "employment-weighted", "population-weighted"):
    check(_frag in _idx, f"research tools caveat/weighting string missing: {_frag}")
check((root / "docs/RESEARCH_TOOLS.md").exists(), "docs/RESEARCH_TOOLS.md missing")
_rt_doc = (root / "docs/RESEARCH_TOOLS.md").read_text(encoding="utf-8")
import statistics as _stats
_wage25 = sorted((float(r["wage"]), r["district_name_uz_lat"], float(r["employed"]))
                 for r in panel if r["year"] == "2025" and r["wage"])
_wv = [x[0] for x in _wage25]
def _q7(_vals, _p):
    _i = (len(_vals) - 1) * _p
    _lo = int(_i)
    _hi = min(_lo + 1, len(_vals) - 1)
    return _vals[_lo] + (_vals[_hi] - _vals[_lo]) * (_i - _lo)
check(len(_wv) == 206, "wage 2025 must cover 206 districts for the worked example")
for _val in (f"{sum(_wv)/len(_wv):,.0f}", f"{_stats.median(_wv):,.0f}",
             f"{_stats.stdev(_wv):,.0f}", f"{_q7(_wv, .25):,.0f}",
             f"{_q7(_wv, .75):,.0f}",
             f"{sum(x[0]*x[2] for x in _wage25)/sum(x[2] for x in _wage25):,.0f}"):
    check(_val in _rt_doc, f"RESEARCH_TOOLS.md wage example stale: {_val}")
check(_wage25[0][1] in _rt_doc and _wage25[-1][1] in _rt_doc,
      "RESEARCH_TOOLS.md wage min/max districts stale")
def _pear(_pairs):
    _xs = [x for x, _ in _pairs]; _ys = [y for _, y in _pairs]
    _mx = sum(_xs) / len(_xs); _my = sum(_ys) / len(_ys)
    return (sum((x - _mx) * (y - _my) for x, y in _pairs)
            / (sum((x - _mx) ** 2 for x in _xs) * sum((y - _my) ** 2 for y in _ys)) ** .5)
def _ranks(_vals):
    _order = sorted(range(len(_vals)), key=lambda i: _vals[i])
    _out = [0] * len(_vals); _i = 0
    while _i < len(_order):
        _j = _i
        while _j + 1 < len(_order) and _vals[_order[_j + 1]] == _vals[_order[_i]]:
            _j += 1
        for _k in range(_i, _j + 1):
            _out[_order[_k]] = (_i + _j) / 2 + 1
        _i = _j + 1
    return _out
import math as _math
for _a, _b, _log in (("wage", "retail_pc", False), ("wage", "retail_pc", True),
                     ("doctors_rate", "beds_rate", False), ("doctors_rate", "beds_rate", True)):
    _pairs = [(float(r[_a]), float(r[_b])) for r in panel
              if r["year"] == "2025" and r[_a] and r[_b]]
    if _log:
        _pairs = [(_math.log10(x), _math.log10(y)) for x, y in _pairs if x > 0 and y > 0]
    _r = _pear(_pairs)
    _rho = _pear(list(zip(_ranks([x for x, _ in _pairs]), _ranks([y for _, y in _pairs]))))
    check(f"{_r:.3f}" in _rt_doc and f"{_rho:.3f}" in _rt_doc,
          f"RESEARCH_TOOLS.md correlation example stale: {_a} x {_b} log={_log} r={_r:.3f} rho={_rho:.3f}")
check(len(panel[0]) - 4 == 54, "panel indicator count changed; update research tools scope/docs")


# --- Phase 13.0 UI polish + taxonomy proposal (layout unchanged) ---
_fresh = "Ma’lumotlar 2026-yil 23-dekabr holatiga"
for _page in ("index.html", "map.html", "history.html"):
    _t = (root / _page).read_text(encoding="utf-8")
    check("Phase 13.0 polish" in _t, f"{_page}: 13.0 polish style missing")
    check(":focus-visible" in _t, f"{_page}: focus-visible style missing")
    check("min-height:44px" in _t, f"{_page}: 44px touch targets missing")
    check("@media print" in _t, f"{_page}: print stylesheet missing")
    check('id="freshness"' not in _t and _fresh not in _t
          and "Data as of" not in _t,
          f"{_page}: freshness line must stay removed (Sobir 2026-12-23)")
_idx = (root / "index.html").read_text(encoding="utf-8")
check(".topbar{flex-wrap:wrap}" in _idx, "index: mobile topbar wrap fix missing")
check("[hidden]{display:block!important}" in _idx,
      "index: print must show all sector panels")
# Option D taxonomy + landing (approved by Sobir 2026-12-23, implemented)
for _sid in ("overview", "people", "economy", "housing-services",
             "environment", "budget", "region"):
    check(f'data-sector-panel="{_sid}"' in _idx,
          f"index: Option D sector panel {_sid} missing")
for _tok in ('id="landing"', 'id="landingmap"', 'id="task-district"',
             'id="task-data"', "SECTOR_ALIASES", 'air:"environment"',
             'housing:"housing-services"', 'regional:"region"',
             "showProfile", "showLanding", "ot-district"):
    check(_tok in _idx, f"index: landing/alias token missing {_tok!r}")
_map = (root / "map.html").read_text(encoding="utf-8")
for _tok in ("SECTOR_ALIASES", "sectorCatalogue", "sectorOfIndicator"):
    check(_tok in _map, f"map: Option D token missing {_tok!r}")
# Every panel indicator appears exactly once across the profile stat tables
_sg = re.search(r"const STAT_GROUPS=(\{.*?\});\n", _idx, re.S)
check(_sg is not None, "STAT_GROUPS missing from index.html")
if _sg:
    _groups = json.loads(_sg.group(1).replace("peoplestats:", '"peoplestats":')
                         .replace("economystats:", '"economystats":')
                         .replace("housingstats:", '"housingstats":'))
    _keys = [k for _tb in _groups.values() for _g, _ks in _tb for k in _ks]
    check(len(_keys) == len(set(_keys)) == 54,
          f"profile stat tables must cover 54 panel indicators once, got {len(_keys)}/{len(set(_keys))}")
    check(set(_keys) == set(expected_panel[4:]),
          f"profile stat keys differ from panel: {sorted(set(_keys) ^ set(expected_panel[4:]))}")
_prop = (root / "docs/UI_REDESIGN_PROPOSAL.md").read_text(encoding="utf-8")
for _tok in ("Option D", "849", "1052", "Migration mapping",
             "Implemented 2026-12-23"):
    check(_tok in _prop, f"UI_REDESIGN_PROPOSAL.md missing {_tok!r}")
_lang_js = (root / "language.js").read_text(encoding="utf-8")
check(_fresh not in _lang_js and "Data as of 23 December 2026" not in _lang_js,
      "language.js: freshness translation row must stay removed")

# --- Phase 13.1 language quality: definitions, glossary, translation hygiene ---
_def_langs = {"uz-Latn": "definition_uz", "uz-Cyrl": "definition_cy",
              "kaa": "definition_kaa", "ru": "definition_ru", "en": "definition_en"}
_cb_by_id = {c["indicator_id"]: c for c in _cb["codebook"]}
for _ind in reg["indicators"]:
    _iid = _ind["indicator_id"]
    _def = _ind.get("definition") or {}
    for _lang, _field in _def_langs.items():
        _text = _def.get(_lang) or ""
        check(len(_text) > 80, f"{_iid}: {_lang} definition missing/too short")
        check(_ind["labels"][_lang] in _text,
              f"{_iid}: {_lang} definition does not name the indicator label")
        check(_cb_by_id[_iid].get(_field) == _text,
              f"{_iid}: codebook {_field} != registry definition")
    check("native review pending" in _ind["definition_status"],
          f"{_iid}: definition_status must flag native review pending")
    if _ind["spatial_support"] == "regional_context":
        check("not a district value" in _def["en"],
              f"{_iid}: regional definition must state not-a-district-value")
    if "current prices" in _ind["unit"] or "actual prices" in _ind["unit"]:
        check("nominal growth is not real growth" in _def["en"],
              f"{_iid}: nominal definition must carry nominal-growth caveat")
    if _ind["quality_flag"] == "official":
        check("methodological definition has not yet been reproduced" in _def["en"],
              f"{_iid}: official definition must flag source methodology pending")
    if _ind["quality_flag"] == "modelled_projection":
        check("not observed data" in _def["en"],
              f"{_iid}: projection definition must state not observed")
for _doc in ("docs/GLOSSARY.md", "docs/LANGUAGE_QA.md"):
    check((root / _doc).exists(), f"{_doc} missing (Phase 13.1)")
_gloss = (root / "docs/GLOSSARY.md").read_text(encoding="utf-8")
for _term in ("tuman", "hudud", "mahalla", "körsatkiç", "manba",
              "rayon", "aymaq", "máhálle", "kórsetkish", "derek", "byudjet"):
    check(_term in _gloss, f"GLOSSARY.md missing term {_term}")
_qa = (root / "docs/LANGUAGE_QA.md").read_text(encoding="utf-8")
for _tok in ("native review", "Karakalpak", "377", "budjet"):
    check(_tok in _qa, f"LANGUAGE_QA.md missing {_tok!r}")
# Translation hygiene: no duplicate keys; Uzbek Latin orthography is
# law ZRU-1184 (Ö/Ğ/Ş/Ç, tutuq ʼ) — full guard in the 1.1.0 section below.
_cells = [re.findall(r'"((?:[^"\\]|\\.)*)"', _r) for _r in rows]
_keys = [_c[0] for _c in _cells]
check(len(_keys) == len(set(_keys)),
      f"duplicate translation keys: {sorted({k for k in _keys if _keys.count(k) > 1})}")
for _page in ("index.html", "map.html", "language.js"):
    check("budjet" not in (root / _page).read_text(encoding="utf-8"),
          f"{_page}: non-standard 'budjet' spelling remains (glossary: byudjet)")
check("budjet" not in (root / "data/indicator_registry.json").read_text(encoding="utf-8"),
      "registry: non-standard 'budjet' spelling remains (glossary: byudjet)")
check('["Definition", "Taʼrif"' in _lang_js,
      "language.js: Definition translation row missing")
check("<details><summary>Definition</summary>" in _idx
      and "definition_kaa" in _idx,
      "index: codebook definition disclosure missing")


# --- Phase 13.2 mobile optimization (layout/sector taxonomy unchanged) ---
for _page in ("index.html", "map.html", "history.html"):
    _t = (root / _page).read_text(encoding="utf-8")
    check("Phase 13.2 mobile" in _t, f"{_page}: 13.2 mobile style missing")
    check('name="viewport" content="width=device-width' in _t,
          f"{_page}: viewport meta missing")
    check("-webkit-text-size-adjust:100%" in _t,
          f"{_page}: text-size-adjust missing")
    check("input,select,textarea{font-size:16px}" in _t,
          f"{_page}: 16px form controls (iOS zoom guard) missing")
_idx132 = (root / "index.html").read_text(encoding="utf-8")
for _tok in ('grid-template-areas:"brand lang" "search search" "data data"',
             "table:has(.minicell){table-layout:fixed",
             "#mahallalist a{display:inline-flex;align-items:center;min-height:44px",
             "#dctable td:first-child,#cbtable td:first-child{position:sticky",
             "label:has(>input[type=checkbox]){min-height:44px",
             "#rtscatter text{font-size:25px}",
             "scroll-snap-type:x proximity"):
    check(_tok in _idx132, f"index: 13.2 token missing {_tok!r}")
_map132 = (root / "map.html").read_text(encoding="utf-8")
for _tok in ('grid-template-areas:"brand lang" "hist hist"',
             ".maptools{display:grid;grid-template-columns:1fr 1fr",
             "table:has(#ranking){table-layout:fixed",
             "#histogram text,#trend text{font-size:24px}"):
    check(_tok in _map132, f"map: 13.2 token missing {_tok!r}")
_hist132 = (root / "history.html").read_text(encoding="utf-8")
for _tok in ("select,button{max-width:100%;width:100%}",
             "label:has(#from),label:has(#to)",
             "#chart text{font-size:30px}"):
    check(_tok in _hist132, f"history: 13.2 token missing {_tok!r}")
check("max-width:calc(100vw - 24px)" in _lang_js
      and "min-height:44px;text-align:left" in _lang_js,
      "language.js: language menu viewport clamp / 44px buttons missing")
_mob = (root / "docs/MOBILE_QA.md").read_text(encoding="utf-8")
for _tok in ("320", "768", "overflow 0", "real-device", "Leaflet",
             "52px", "20px", "44px"):
    check(_tok in _mob, f"MOBILE_QA.md missing {_tok!r}")


# --- Phase 15.0 public release package (local; not merged/live) ---
import json as _json15
for _f in ("CHANGELOG.md", "CITATION.cff", "version.json", "sitemap.xml",
           "robots.txt", "og-image.svg", "docs/MAINTENANCE.md",
           "docs/RELEASE_CHECKLIST.md"):
    check((root / _f).exists(), f"{_f} missing (Phase 15.0)")
_ver = _json15.loads((root / "version.json").read_text(encoding="utf-8"))
check(_ver.get("version") == "1.9.1", "version.json: version must be 1.9.1")
check(_ver.get("indicators") == len(ids),
      "version.json: indicators must match registry count")
check(_ver.get("districts") == universe, "version.json: districts must match universe")
check("1.1.0 released" in _ver.get("status", ""),
      "version.json: status must state 1.1.0 released")
_readme = (root / "README.md").read_text(encoding="utf-8")
for _tok in ("Honest-geography principles", "District measured",
             "Regional context", "National context", "How to cite",
             "1.0.0", "CC BY 4.0", "docs/GAPS.md",
             "docs/MAINTENANCE.md", "docs/RELEASE_CHECKLIST.md",
             "Karakalpak district names are not invented",
             "github.com/Sobirbe/ochiq-tuman/issues"):
    check(_tok in _readme, f"README.md missing {_tok!r} (Phase 15.0)")
_chg = (root / "CHANGELOG.md").read_text(encoding="utf-8")
for _ph in ("7.0", "7.1", "7.2", "7.3", "8.0", "8.1", "8.2", "8.3", "9.0",
            "9.1", "10.0", "10.1", "10.2", "10.3", "11.0", "11.1", "12.0",
            "12.1", "13.0", "13.1", "13.2", "14.0", "15.0"):
    check(f"Phase {_ph}" in _chg, f"CHANGELOG.md missing Phase {_ph}")
check("## 1.0.0" in _chg and "Known limitations" in _chg, "CHANGELOG.md must carry 1.0.0 + limitations")
_maint = (root / "docs/MAINTENANCE.md").read_text(encoding="utf-8")
for _tok in ("Update calendar", "SIAT refresh procedure", "Annual tasks",
             "Versioning", "Deploy checklist", "Rollback",
             "never replace", "merged PR is not live"):
    check(_tok in _maint, f"MAINTENANCE.md missing {_tok!r}")
_rel = (root / "docs/RELEASE_CHECKLIST.md").read_text(encoding="utf-8")
for _tok in ("Merge the stack", "Workflow paste", "Live verification",
             "Decisions pending Sobir", "Sector taxonomy", "composite",
             "native review", "GeoJSON", "MEF",
             "DRAFT ONLY, do not publish",
             "cp data/economy_context.csv", "data/ochiq_tuman.xlsx _site/data/",
             "cp version.json sitemap.xml robots.txt og-image.svg _site/",
             "Never replace"):
    check(_tok in _rel, f"RELEASE_CHECKLIST.md missing {_tok!r}")
for _lang_head in ("Uzbek (Latin) — draft", "Russian — draft",
                   "English — draft", "Karakalpak — draft"):
    check(_lang_head in _rel, f"RELEASE_CHECKLIST.md missing announcement {_lang_head}")
_cff = (root / "CITATION.cff").read_text(encoding="utf-8")
for _tok in ("cff-version: 1.2.0", 'version: "1.9.1"',
             "Ochiq Tuman project", "Author is the project name"):
    check(_tok in _cff, f"CITATION.cff missing {_tok!r}")
_sitemap = (root / "sitemap.xml").read_text(encoding="utf-8")
for _u in ("https://sobirbe.github.io/ochiq-tuman/",
           "https://sobirbe.github.io/ochiq-tuman/map.html",
           "https://sobirbe.github.io/ochiq-tuman/history.html"):
    check(f"<loc>{_u}</loc>" in _sitemap, f"sitemap.xml missing {_u}")
_robots = (root / "robots.txt").read_text(encoding="utf-8")
check("Sitemap: https://sobirbe.github.io/ochiq-tuman/sitemap.xml" in _robots,
      "robots.txt: sitemap line missing")
check("<svg" in (root / "og-image.svg").read_text(encoding="utf-8"),
      "og-image.svg: not an SVG")
for _page in ("index.html", "map.html", "history.html"):
    _t15 = (root / _page).read_text(encoding="utf-8")
    for _tok in ('name="description"', 'name="theme-color"',
                 'rel="canonical"', 'property="og:title"',
                 'property="og:description"', 'property="og:url"',
                 'property="og:image"', 'name="twitter:card"'):
        check(_tok in _t15, f"{_page}: meta {_tok} missing (Phase 15.0)")
# Internal markdown links in release documents must resolve.
for _doc in ("README.md", "CHANGELOG.md", "docs/MAINTENANCE.md",
             "docs/RELEASE_CHECKLIST.md"):
    _txt = (root / _doc).read_text(encoding="utf-8")
    for _target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", _txt):
        if _target.startswith(("http://", "https://", "mailto:")):
            continue
        check((root / _target).exists(),
              f"{_doc}: internal link target missing: {_target}")
    for _target in re.findall(r"`((?:docs|data|scripts)/[A-Za-z0-9_./-]+)`", _txt):
        if "*" in _target or _target.endswith("/"):
            continue
        if _target in ("data/district_maps.geojson", "data/district_area.json"):
            continue  # CI-generated build outputs, not committed
        check((root / _target).exists(),
              f"{_doc}: referenced path missing: {_target}")
_road15 = (root / "docs/ROADMAP.md").read_text(encoding="utf-8")
check("release package prepared locally" in _road15,
      "ROADMAP.md: 15.0 status must be honest (prepared locally)")
check("done locally 2026-12-23 (stacked branch, not merged/live" in _road15,
      "ROADMAP.md: 8.3 status must be honest (local, not merged/live)")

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


# --- Cache-busting build stamp must match content hash ---
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("bump_build", root / "scripts/bump_build.py")
_bump = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_bump)
_build = _bump.compute()
for _page, _found in _bump.stamps().items():
    check(_found == [_build],
          f"{_page} build stamp {_found} != content hash {_build}; "
          "run python3 scripts/bump_build.py")
    _html = (root / _page).read_text(encoding="utf-8")
    check(f'language.js?v={_build}' in _html,
          f"{_page} language.js not cache-busted with build {_build}")
    check('fetch("data/' not in _html,
          f"{_page} has an unversioned data fetch; wrap in otUrl()")
check(json.loads((root / "version.json").read_text(encoding="utf-8")).get("build") == _build,
      "version.json build != content hash; run python3 scripts/bump_build.py")

# --- Performance guards (2026-12-23) ---
_bb = (root / "scripts/build_boundaries.py").read_text(encoding="utf-8")
check("coverage_simplify" in _bb and "DISPLAY_TOLERANCE = 0.002" in _bb,
      "display boundaries must stay coverage-simplified (performance)")
_ba = (root / "scripts/build_area.py").read_text(encoding="utf-8")
check("data/boundary_source.geojson" in _ba,
      "area/density must come from full boundary source, not display geometry")
_idx = (root / "index.html").read_text(encoding="utf-8")
check("window.otLoadPanel" in _idx and _idx.count('fetch(otUrl("data/SIAT_panel.csv"))') == 1,
      "panel must lazy-load via otLoadPanel only (landing performance)")

# --- Phase 15 performance guards (2026-12-26) ---
# Gzip-9 page-weight budgets: current size + ~6% headroom. Raising a
# budget is a deliberate decision (docs/PERFORMANCE.md), not a reflex.
import gzip as _gzip
for _f, _cap in (("index.html", 136_000), ("language.js", 71_000),
                 ("map.html", 22_000), ("history.html", 4_400)):
    _gz = len(_gzip.compress((root / _f).read_bytes(), 9))
    check(_gz <= _cap,
          f"{_f} gzip {_gz} exceeds Phase 15 budget {_cap}; "
          "trim or raise the budget deliberately in docs/PERFORMANCE.md")
for _page in ("index.html", "map.html", "history.html"):
    _html = (root / _page).read_text(encoding="utf-8")
    check(f'<link rel="preload" as="script" href="language.js?v={_build}">' in _html,
          f"{_page} must preload language.js with the build stamp "
          "(it is discovered late in the document otherwise)")
for _page in ("index.html", "map.html"):
    _html = (root / _page).read_text(encoding="utf-8")
    check(f'<link rel="preload" as="fetch" crossorigin="anonymous" '
          f'href="data/district_maps.geojson?v={_build}">' in _html,
          f"{_page} must preload district_maps.geojson as fetch with the "
          "build stamp (crossorigin must match fetch() or it downloads twice)")
_map = (root / "map.html").read_text(encoding="utf-8")
check('<link rel="preconnect" href="https://unpkg.com" crossorigin>' in _map,
      "map.html must preconnect to unpkg (blocking Leaflet CSS/JS)")
check("https://unpkg.com/leaflet@1.9.4/" in _map,
      "Leaflet must stay pinned to an exact version on unpkg")
# No new render-blocking external assets: Leaflet on map.html is the only
# allowed external script/stylesheet; everything else is same-origin.
import re as _re15
for _page in ("index.html", "map.html", "history.html"):
    _html = (root / _page).read_text(encoding="utf-8")
    for _tag in _re15.findall(r'<(?:script|link)[^>]+(?:src|href)="https?://[^"]+"[^>]*>', _html):
        if 'rel="canonical"' in _tag or 'rel="preconnect"' in _tag or 'rel="dns-prefetch"' in _tag:
            continue
        check(_page == "map.html" and "unpkg.com/leaflet@1.9.4" in _tag,
              f"{_page} has a render-blocking external asset: {_tag[:120]}")
check('addEventListener("ot-datacentre-open",maybeLoad)' in _idx
      and '$("rtstatus").getBoundingClientRect()' in _idx,
      "research tools must defer until their section nears the viewport "
      "(Phase 15: no eager panel+codebook on data-centre open)")

# --- Static district pages guard (2026-12-23) ---
import tempfile as _tf
_spec2 = _ilu.spec_from_file_location("build_static_pages", root / "scripts/build_static_pages.py")
_bsp = _ilu.module_from_spec(_spec2); _spec2.loader.exec_module(_bsp)
with _tf.TemporaryDirectory() as _td:
    _slugs, _urls = _bsp.main(_td)
    _files = list(Path(_td).glob("*.html"))
    check(len(_slugs) == 206 and len(set(_slugs.values())) == 206,
          "static pages: need 206 unique district slugs")
    check(len(_urls) == 1030, f"static pages: expected 1030 language urls, got {len(_urls)}")
    check(len(_files) >= 1030, f"static pages: only {len(_files)} html files generated")
    _nukus = (Path(_td) / "nukus-city.en.html").read_text(encoding="utf-8")
    check("356" in _nukus and "100" in _nukus and "?soato=1735401" in _nukus
          and 'hreflang="kaa"' in _nukus
          and "Source: SIAT (years in table)" in _nukus
          and "© OpenStreetMap contributors (ODbL)" in _nukus
          and "?sector=datacentre&amp;lang=en#sources" in _nukus
          and "Ochiq Tuman project (2026)" not in _nukus,
          "static pages: Nukus spot-check (population/link/hreflang/short source) failed")
    check((Path(_td) / "toytepa.html").exists(),
          "static pages: former-name alias page missing")
    _chil = (Path(_td) / "chilanzar-district.html").read_text(encoding="utf-8")
    check("Çilonzor tumani — Toşkent şahri | Oçiq Tuman" in _chil
          and "Chilonzor" not in _chil and "Toshkent" not in _chil,
          "static pages: Uzbek page must use ZRU-1184 spelling (Çilonzor/Toşkent)")
    # Sibling polygons are same-language links with rich title/aria and
    # hover/focus lift in all five languages (v1.2.1).
    for _suffix, _pop_lab, _comp_lab in (
            ("", "Aholi:", "Kompozit indeks:"),
            (".uzc", "Аҳоли:", "Композит индекс:"),
            (".kaa", "Xalıq:", "Kompozit indeks:"),
            (".ru", "Население:", "Композитный индекс:"),
            (".en", "Population:", "Composite index:")):
        _page = (Path(_td) / f"nukus-city{_suffix}.html").read_text(encoding="utf-8")
        _links = re.findall(
            r'<a href="([^"]+)" tabindex="0" aria-label="([^"]+)">'
            r'<title>([^<]+)</title><path class="sib"', _page)
        check(len(_links) >= 10
              and all(h.endswith(f"{_suffix}.html") for h, _, _ in _links)
              and all(h != f"nukus-city{_suffix}.html" for h, _, _ in _links)
              and any(_pop_lab in a and _comp_lab in a and "(2025)" in a
                      for _, a, _ in _links)
              and "a:hover .sib" in _page and "a:focus-visible .sib" in _page,
              f"static pages: sibling links/title/aria/hover missing ({_suffix or 'uz'})")
    _chil_en = (Path(_td) / "chilanzar-district.en.html").read_text(encoding="utf-8")
    check("Chilanzar district — Tashkent city | Ochiq Tuman" in _chil_en,
          "static pages: English page must keep English names/brand")
check("build_static_pages" in (root / "scripts/build_area.py").read_text(encoding="utf-8"),
      "static pages must generate in CI build step (build_area.py), no workflow paste")
check(_sitemap.count("/district/") >= 206,
      "sitemap.xml must list 206 static district pages")



# --- IMRS/HSE adaptation rating guard (1.0.1, Atlas 2026 p. 74) ---
_imrs = json.loads((root / "data/imrs_rating.json").read_text(encoding="utf-8"))
check(len(_imrs["units"]) == 22, "imrs_rating: expected 22 units")
check([r["places"] for r in _imrs["risks"]] == [166, 142, 195, 195, 195],
      "imrs_rating: places per rating changed")
check(_imrs["atlas_units"] == 195 and _imrs["site_districts"] == 206,
      "imrs_rating: 195 vs 206 universe caveat missing")
_top = []
for _u in _imrs["units"]:
    _n = sum(1 for _r in _imrs["risks"]
             if _u["ranks"][_r["id"]]
             and any(_x <= _r["top_max"] for _x in _u["ranks"][_r["id"]]))
    check(_n == _u["top25_risks"] and _n >= 3,
          f"imrs_rating {_u['unit_en']}: top25 count {_n} != {_u['top25_risks']}")
    _top.append(_n)
    for _r in _imrs["risks"]:
        _cell = _u["ranks"][_r["id"]]
        check(_cell is None or (len(_cell) == 3
              and all(1 <= _x <= _r["places"] for _x in _cell)),
              f"imrs_rating {_u['unit_en']} {_r['id']}: bad rank triple {_cell}")
    for _code in _u["soato_codes"]:
        check(_code in panel_codes, f"imrs_rating {_u['unit_en']}: unknown SOATO {_code}")
        check(_code[:4] == _u["region_code"],
              f"imrs_rating {_u['unit_en']}: SOATO {_code} outside region")
check(sorted(_top) == [3] * 17 + [4] * 4 + [5],
      f"imrs_rating: top25 distribution {_top} != book (17x3, 4x4, Qarshi 5)")
_qarshi = next(_u for _u in _imrs["units"] if _u["unit_en"] == "Qarshi")
check(_qarshi["soato_codes"] == ["1710224"]
      and _qarshi["ranks"]["floods"] == [3, 1, 14]
      and _qarshi["ranks"]["heat_waves"] == [44, 11, 8],
      "imrs_rating: Qarshi must be the district with printed ranks")
_tash = next(_u for _u in _imrs["units"] if _u["unit_en"] == "Tashkent")
check(_tash["soato_codes"] == [] and _tash["region_code"] == "1726"
      and _tash["ranks"]["precipitation_agriculture"] is None
      and _tash["ranks"]["heat_waves"] == [1, 1, 1],
      "imrs_rating: Tashkent must stay city-wide (region 1726, no single SOATO)")
with open(root / "data/imrs_rating.csv", encoding="utf-8", newline="") as _fh:
    check(sum(1 for _ in _fh) - 1 == 22, "imrs_rating.csv rows != 22")
_idx_imrs = (root / "index.html").read_text(encoding="utf-8")
_mi = re.search(r"/\*IMRS_START\*/const IMRS_RATING=(\{.*?\});/\*IMRS_END\*/",
                _idx_imrs, re.S)
check(_mi is not None, "index.html: embedded IMRS_RATING block missing")
if _mi:
    _emb = json.loads(_mi.group(1))
    check(len(_emb["units"]) == 22, "embedded IMRS_RATING units != 22")
    check(_emb["risks"] == [[_r["id"], _r["places"], _r["top_max"]]
                            for _r in _imrs["risks"]],
          "embedded IMRS_RATING risks differ from data/imrs_rating.json")
    for _eu, _u in zip(_emb["units"], _imrs["units"]):
        check(_eu == [_u["region_code"], _u["soato_codes"], _u["top25_risks"],
                      [_u["ranks"][_r["id"]] for _r in _imrs["risks"]]],
              f"embedded IMRS_RATING differs from JSON for {_u['unit_en']}")
for _tok in ('id="imrs-rating"', 'id="imrs-badge"', "drawImrs()",
             'location.hash==="#imrs-rating"',
             "ochiq-ecoatlas/plates.html?lang=", "#plate-9",
             "data/imrs_rating.json", "data/imrs_rating.csv",
             "docs/IMRS_RATING.md"):
    check(_tok in _idx_imrs, f"index.html IMRS token missing: {_tok}")
_lang_imrs = (root / "language.js").read_text(encoding="utf-8")
for _key in ("Climate adaptation rating (IMRS/HSE Atlas, 2026)",
             "Read with care: the Atlas ranks 195 cities/districts",
             "absence from it does not mean low risk",
             "Davlatobod and Yangi Namangan",
             "Uchquduq city into Uchquduq district",
             "not recomputed by Ochiq Tuman",
             "Hazard maps (hazard only) on Ochiq EcoAtlas, plate IX"):
    check(_key in _lang_imrs, f"language.js IMRS caveat missing: {_key[:50]}")
check((root / "docs/IMRS_RATING.md").exists(), "docs/IMRS_RATING.md missing")
check(json.loads((root / "version.json").read_text(encoding="utf-8"))["version"] == "1.9.1",
      "version.json must be 1.9.1")

# --- IMRS/HSE Atlas context guard (1.0.2, Atlas 2026 pp. 28, 52-54) ---
_ctx = json.loads((root / "data/imrs_context.json").read_text(encoding="utf-8"))
check(len(_ctx["regions"]) == 14, "imrs_context: expected 14 regions")
check({r["region_code"] for r in _ctx["regions"]} == region_codes,
      "imrs_context: region codes differ from district_names regions")
check(_ctx["totals"] == {"flood_deaths_per_year": 219,
                         "flood_losses_usd_m_per_year": 398.6,
                         "flood_affected_per_year": 220059},
      f"imrs_context: totals changed {_ctx['totals']}")
check(sum(r["flood_deaths_per_year"] for r in _ctx["regions"]) == 219,
      "imrs_context: deaths must sum to Atlas p. 27 figure 219")
_kk = next(r for r in _ctx["regions"] if r["region_code"] == "1735")
check((_kk["flood_deaths_per_year"], _kk["flood_losses_usd_m_per_year"],
       _kk["flood_affected_per_year"]) == (32, 65.2, 32224),
      "imrs_context: Karakalpakstan flood row changed")
_urban = {r["region_code"]: r["urban_share_pct"] for r in _ctx["regions"]}
check(_urban["1730"] == 56.8 and _urban["1733"] == 33.0
      and _urban["1726"] == 100.0,
      "imrs_context: urban endpoints Fergana 56.8 / Khorezm 33.0 changed")
check(_ctx["population"]["site_base_2026"] == 39023600
      and _ctx["population"]["site_projection_2030_central"] == 42134000
      and _ctx["population"]["site_projection_2035_central"] == 46381300,
      "imrs_context: site base/projection figures changed")
check("54.5" in " ".join(_ctx["caveats"]),
      "imrs_context: urban 54.5% inconsistency caveat missing")
with open(root / "data/imrs_context.csv", encoding="utf-8", newline="") as _fh:
    check(sum(1 for _ in _fh) - 1 == 14, "imrs_context.csv rows != 14")
_mc = re.search(r"/\*IMRSCTX_START\*/const IMRS_CONTEXT=(\{.*?\});/\*IMRSCTX_END\*/",
                _idx_imrs, re.S)
check(_mc is not None, "index.html: embedded IMRS_CONTEXT block missing")
if _mc:
    _embc = json.loads(_mc.group(1))
    check(_embc["regions"] == [[r["region_code"], r["flood_deaths_per_year"],
                                r["flood_losses_usd_m_per_year"],
                                r["flood_affected_per_year"],
                                r["urban_share_pct"]]
                               for r in _ctx["regions"]],
          "embedded IMRS_CONTEXT regions differ from data/imrs_context.json")
    check(_embc["totals"] == [219, 398.6, 220059],
          "embedded IMRS_CONTEXT totals changed")
for _tok in ('id="imrs-population"', 'id="imrs-flood"', 'id="imrs-urban"',
             "drawImrsContext()", 'location.hash==="#imrs-population"',
             'location.hash==="#imrs-flood"', 'location.hash==="#imrs-urban"',
             "data/imrs_context.json", "data/imrs_context.csv",
             "blob/main/docs/IMRS_CONTEXT.md", "districts are not ranked by them",
             "no regional forecast numbers are shown here"):
    check(_tok in _idx_imrs, f"index.html IMRS context token missing: {_tok}")
for _key in ("Census and population outlook (national context)",
             "Flood losses by region (regional context)",
             "Urban population share by region (regional context)",
             "internal inconsistency in the book",
             "54.5% urbanisation",
             "Country Risk Profile: Uzbekistan (CAREC Program, 2022)"):
    check(_key in _lang_imrs, f"language.js IMRS context caveat missing: {_key[:50]}")
check((root / "docs/IMRS_CONTEXT.md").exists(), "docs/IMRS_CONTEXT.md missing")

# --- Data corrections guards (2026-12-25 review, docs/DATA_CORRECTIONS.md) ---
import sys as _sys
_sys.path.insert(0, str(root / "scripts"))
from data_corrections import (AMENITIES, KEPT_GAS_ZEROS, clean_amenity_records,
                              pre_formation)
# Dwellings identity total = apartment + individual, everywhere.
for _r in panel:
    _t, _a, _i = (_r["dwellings_total"], _r["dwellings_apartment_buildings"],
                  _r["dwellings_individual_houses"])
    if _t and _a and _i:
        check(abs(float(_t) - float(_a) - float(_i)) < 1,
              f"dwellings identity break {_r['soato_code']} {_r['year']}")
_chil = {r["year"]: r for r in panel if r["soato_code"] == "1726294"}
check(_chil["2010"]["dwellings_apartment_buildings"] == "60014"
      and _chil["2018"]["dwellings_apartment_buildings"] == "61198",
      "Chilonzor apartment dwellings 2010/2018 regressed (code swap)")
check(all(not r["dwellings_apartment_buildings"] for r in panel
          if r["soato_code"] == "1726292" and int(r["year"]) < 2019),
      "Yangihayot pre-formation dwellings reappeared")
# Amenities: no pre-formation rows, no placeholder zeros beyond allowlist.
_env_rows = list(csv.DictReader(open(root / "data/environment_official.csv",
                                     encoding="utf-8")))
for _r in _env_rows:
    if _r["indicator_id"] in AMENITIES:
        check(not pre_formation(_r["geography_code"], int(_r["year"])),
              f"pre-formation amenity row {_r}")
        if float(_r["value"]) == 0:
            check((_r["geography_code"], int(_r["year"])) in KEPT_GAS_ZEROS
                  and _r["indicator_id"] == "gas_share",
                  f"placeholder amenity zero {_r}")
_kept, _dropped = clean_amenity_records(_env_rows)
check(not _dropped, f"amenity corrections not idempotent: {_dropped[:3]}")
# Investment identity guards.
for _r in panel:
    _t, _pc = _r["investment_fixed_assets"], _r["investment_fixed_assets_pc"]
    check(not (_t.strip() in ("0", "0.0") and _pc.strip()),
          f"investment total 0 with positive pc {_r['soato_code']} {_r['year']}")
    if int(_r["year"]) == 2016:
        check(not _pc.strip(),
              f"2016 investment pc must stay nulled {_r['soato_code']}")
    if int(_r["year"]) >= 2017 and _t and _pc and _r["population"]:
        _ratio = float(_pc) / (float(_t) * 1e6 / float(_r["population"]))
        # ~0.99 normally; districts around boundary changes (formation/
        # split years, docs/ADMIN_HISTORY.md) use a different population
        # denominator in the per-capita calculation, ratios to ~1.24.
        _ok = 0.88 <= _ratio <= 1.25 or (_r["soato_code"] == "1727237"
                and _r["year"] == "2017")  # Zangiota pre-split denominator
        check(_ok, f"investment identity ratio {_ratio:.3f} "
                   f"{_r['soato_code']} {_r['year']}")
# Urban caveat: 50.1% weighted (45.6% excl. Tashkent city), never ~45%.
from collections import defaultdict as _dd
_pop26 = _dd(int)
for _r in panel:
    if _r["year"] == "2026" and _r["population"]:
        _pop26[_r["soato_code"][:4]] += int(_r["population"])
_w = (sum(_pop26[r["region_code"]] * r["urban_share_pct"]
          for r in _ctx["regions"])
      / sum(_pop26[r["region_code"]] for r in _ctx["regions"]))
check(abs(_w - 50.13) < 0.05, f"urban weighted mean {_w:.2f} != 50.13")
for _fn in ("index.html", "language.js", "docs/IMRS_CONTEXT.md",
            "data/imrs_context.json"):
    _txt = (root / _fn).read_text(encoding="utf-8")
    check("about 45%" not in _txt and "taxminan 45%" not in _txt,
          f"{_fn}: stale urban ~45% caveat")
check("50.1%" in _ctx["caveats"][0], "imrs_context caveat must state 50.1%")
# Registry: IMRS registered, honest breakdown, headline claims.
from collections import Counter as _Counter
_counts = _Counter(i["spatial_support"] for i in reg["indicators"])
check(_counts == {"district_measured": 75, "district_aggregated_grid": 6,
                  "regional_context": 34, "national_context": 18,
                  "point_station": 2},
      f"registry spatial-support breakdown changed: {dict(_counts)}")
for _iid in ("imrs_adaptation_rating", "imrs_flood_deaths",
             "imrs_flood_losses", "imrs_flood_affected", "imrs_urban_share",
             "imrs_census_2026_preliminary"):
    check(_iid in ids, f"IMRS indicator {_iid} not registered")
check("135 registered indicators" in index_html and "81 district-level" in index_html,
      "index.html headline count claim not honest")
check("129 indicators for all 206" not in index_html,
      "index.html stale 129-for-all-206 claim")
# Namangan combined PM2.5 label in static builder + report.
check("combined" in (root / "scripts/build_static_pages.py").read_text(
        encoding="utf-8").split("PM2.5 2024")[1][:200],
      "static pages: Namangan combined PM2.5 label missing")
check("Namangan city + district combined" in index_html,
      "report: Namangan combined PM2.5 label missing")


# --- UX/SEO/a11y guards (batch 3) ---
_lang_js = (root / "language.js").read_text(encoding="utf-8")
check('"uz-cyrl":"cy"' in _lang_js, "language.js: uz-Cyrl alias missing")
check('path.setAttribute("tabindex","0")' in index_html
      and 'path.setAttribute("role","button")' in index_html
      and 'e.key==="Enter"' in index_html,
      "index.html: keyboard map picking missing")
check(":focus-visible" in index_html and "#landingmap>path:focus-visible" in index_html,
      "index.html: map focus style missing")
check("og-image.png" in index_html and "og-image.svg" not in index_html,
      "index.html: og:image must be PNG")
_sm = (root / "sitemap.xml").read_text(encoding="utf-8")
check(_sm.count("<url>") == 1033, f"sitemap urls {_sm.count('<url>')} != 1033")
check(_sm.count(".en.html") == 206 and _sm.count(".kaa.html") == 206,
      "sitemap must list language variants")
check("2026-12-23</lastmod>" not in _sm, "sitemap lastmod stale")
check('class="sr-only" data-sector-heading=' in index_html,
      "sector headings must be sr-only (no duplicated tab labels)")



# --- Uzbek Latin orthography guard: law ZRU-1184 (1.1.0) ---
# Ö/Ğ/Ş/Ç replace o‘/g‘/sh/ch; tutuq belgisi is ʼ; ng spelling unchanged.
# Fail on old-orthography Uzbek Latin strings. Documented exceptions
# (docs/LANGUAGE_QA.md): search aliases (search_aliases_uz_lat, admin
# former-name aliases), verbatim citations / other-language proper names
# (en/ru/kaa/uz-Cyrl cells are never scanned), URLs/slugs/codes/identifiers
# (protected in uz_latn.old_forms), and old spellings quoted in the
# changelog/language-QA change descriptions.
import sys as _sys
_sys.path.insert(0, str(root / "scripts"))
from uz_latn import convert as _uz_convert, fold_search as _uz_fold, old_forms as _uz_old


def _uz_check(value, where):
    if isinstance(value, str) and value:
        bad = _uz_old(value)
        check(not bad, f"ZRU-1184 old Uzbek Latin form {bad} in {where}: {value[:70]!r}")


def _uz_walk(obj, where):
    if isinstance(obj, dict):
        for _k, _v in obj.items():
            if _k in ("uz-Latn", "label_uz", "definition_uz", "name_uz_lat",
                      "former_name", "min_district", "max_district"):
                _uz_check(_v, f"{where}.{_k}")
            elif _k == "names" and isinstance(_v, dict):
                _uz_check(_v.get("uz"), f"{where}.names.uz")
            elif _k in ("search_aliases_uz_lat", "aliases"):
                continue  # documented exception: pre-2027 search aliases
            else:
                _uz_walk(_v, where)
    elif isinstance(obj, list):
        for _v in obj:
            _uz_walk(_v, where)


for _c in _cells:
    _uz_check(_c[1], "language.js uz cell")
check("Özbekça" in _lang_js and "O‘zbekcha" not in _lang_js,
      "language.js: Uzbek language label must be Özbekça")
for _row in ('["OCHIQ TUMAN", "OÇIQ TUMAN"', '["Ochiq Tuman", "Oçiq Tuman"'):
    check(_row in _lang_js, f"language.js: brand row missing {_row}")
for _rel in ("data/district_names.json", "data/indicator_registry.json",
             "data/codebook.json", "data/data_manifest.json",
             "data/benchmarking.json", "data/composite.json",
             "data/thematic_maps.json", "data/environment_dashboard.json",
             "data/inequality.json", "data/admin_crosswalk.json"):
    _uz_walk(json.loads((root / _rel).read_text(encoding="utf-8")), _rel)
_envdash = json.loads((root / "data/environment_dashboard.json").read_text(encoding="utf-8"))
for _grp in ("regions", "districts"):
    for _row in _envdash[_grp]:
        _uz_check(_row[1], f"environment_dashboard {_grp} name")
_comp_uz = json.loads((root / "data/composite.json").read_text(encoding="utf-8"))
for _grp in ("top10", "bottom10"):
    for _t in _comp_uz.get(_grp, []):
        _uz_check(_t.get("name"), f"composite {_grp} name")
_mah = json.loads((root / "data/mahalla_index.json").read_text(encoding="utf-8"))
for _g in _mah["groups"].values():
    for _m in _g["mahallas"]:
        _uz_check(_m[1], "mahalla_index name")
for _rel, _cols in (("data/SIAT_panel.csv", ["district_name_uz_lat"]),
                    ("data/composite.csv", ["district_name_uz_lat"]),
                    ("data/population_projections.csv", ["district_name_uz_lat"]),
                    ("data/codebook.csv", ["label_uz", "definition_uz"]),
                    ("data/mahalla_index.csv", ["mahalla_name"]),
                    ("data/inequality.csv", ["min_district", "max_district"])):
    for _r in csv.DictReader(open(root / _rel, encoding="utf-8")):
        for _col in _cols:
            _uz_check(_r.get(_col), f"{_rel} {_col}")
# Search aliases: old forms kept, fold to the new name
for _grp in ("regions", "districts"):
    for _d in names[_grp]:
        for _alias in _d.get("search_aliases_uz_lat", []):
            check(_uz_convert(_alias) == _d["name_uz_lat"]
                  and _uz_fold(_alias) == _uz_fold(_d["name_uz_lat"]),
                  f"{_grp} search alias {_alias!r} does not fold to {_d['name_uz_lat']!r}")
check(any(d.get("search_aliases_uz_lat") for d in names["districts"]),
      "district_names: pre-2027 search aliases missing")
# Embedded page data + search folding
for _page in ("index.html", "map.html", "history.html"):
    _txt = (root / _page).read_text(encoding="utf-8")
    for _v in re.findall(r'"uz-Latn"\s*:\s*"((?:[^"\\]|\\.)*)"', _txt):
        _uz_check(json.loads('"' + _v + '"'), f"{_page} uz-Latn value")
_idx_uz = (root / "index.html").read_text(encoding="utf-8")
check("otFold" in _idx_uz and 'replace(/ö/g,"o\'")' in _idx_uz
      and 'replace(/ş/g,"sh")' in _idx_uz and 'replace(/ç/g,"ch")' in _idx_uz
      and 'replace(/ğ/g,"g\'")' in _idx_uz,
      "index.html: search must fold Ö/Ğ/Ş/Ç to old forms (ZRU-1184)")
for _tok in ("Çilonzor tumani", "Toşkent şahri", "Ğuzor tumani", "Özbekiston"):
    check(_tok in _idx_uz, f"index.html: new-orthography token missing {_tok}")
for _old, _new in (("O'zbek", "Özbek"), ("Toshkent", "Toşkent"),
                   ("Chilonzor", "Çilonzor"), ("G'uzor", "Ğuzor"),
                   ("ma'lumot", "maʼlumot")):
    check(_uz_fold(_old) == _uz_fold(_new),
          f"search fold: {_old} must match {_new}")
check(_bsp.slugify("Çilonzor") == "chilonzor"
      and _bsp.slugify("Töytepa") == "toytepa"
      and _bsp.slugify("Ğuzor") == "guzor",
      "static slugs must fold new letters back to pre-2027 URLs")
# Generator scripts: Uzbek literals (L() first arg, uz-Latn dict values,
# static-page uz dict) must already be in the new orthography
import ast as _ast
for _script in sorted((root / "scripts").glob("*.py")):
    if _script.name in ("check_site.py", "uz_latn.py"):
        continue
    _tree = _ast.parse(_script.read_text(encoding="utf-8"))
    for _node in _ast.walk(_tree):
        if isinstance(_node, _ast.Call) and isinstance(_node.func, _ast.Name) \
                and _node.func.id == "L" and _node.args \
                and isinstance(_node.args[0], _ast.Constant):
            _uz_check(_node.args[0].value, f"{_script.name} L() uz")
        if isinstance(_node, _ast.Dict):
            for _k, _v in zip(_node.keys, _node.values):
                if isinstance(_k, _ast.Constant) and _k.value in (
                        "uz-Latn", "label_uz", "definition_uz") \
                        and isinstance(_v, _ast.Constant):
                    _uz_check(_v.value, f"{_script.name} {_k.value}")
                if _script.name == "build_static_pages.py" \
                        and isinstance(_k, _ast.Constant) and _k.value == "uz" \
                        and isinstance(_v, _ast.Dict):
                    for _vv in _v.values:
                        if isinstance(_vv, _ast.Constant):
                            _uz_check(_vv.value, "build_static_pages uz dict")
for _doc in ("docs/GLOSSARY.md", "docs/LANGUAGE_QA.md", "CHANGELOG.md"):
    check("ZRU-1184" in (root / _doc).read_text(encoding="utf-8"),
          f"{_doc}: ZRU-1184 orthography note missing")
check("ko‘rsatkich" not in _gloss and "körsatkiç" in _gloss,
      "GLOSSARY.md: Uzbek terms must use ZRU-1184 spelling")


# --- Reproducibility / stale-count guards (batch 4) ---
check((root / "docs/REPRODUCIBILITY.md").exists()
      and (root / "requirements.txt").exists(),
      "reproducibility doc / requirements missing")
for _fn in ("docs/GAPS.md", "docs/QA_REPORT.md", "docs/LANGUAGE_QA.md",
            "docs/RELEASE_CHECKLIST.md", "README.md"):
    _txt = (root / _fn).read_text(encoding="utf-8")
    check("129 indicators" not in _txt and "129 registry" not in _txt
          and "377 translation" not in _txt.replace(
              "377 at Phase 13.1", "").replace("stayed 377", ""),
          f"{_fn}: stale indicator/translation count")
check("provisional pending" not in (root / "docs/GAPS.md").read_text(encoding="utf-8"),
      "GAPS: composite weights are confirmed, not provisional")
for _fn in ("docs/BENCHMARKING.md", "docs/COMPOSITE.md"):
    check("0.5 × (ties" in (root / _fn).read_text(encoding="utf-8"),
          f"{_fn}: exact percentile formula missing")
# Percentile formula recompute: lowest=0, highest=100, ties split.
_bench = list(csv.DictReader(open(root / "data/benchmarking.csv", encoding="utf-8")))
_seen_ind = set()
for _r in _bench:
    _iid = _r["indicator_id"]
    if _iid in _seen_ind:
        continue
    _seen_ind.add(_iid)
    _vals = [float(x[_iid]) for x in panel
             if x["year"] == _r["year"] and x[_iid] != ""]
    _n = len(_vals)
    _v = next(float(x[_iid]) for x in panel if x["year"] == _r["year"]
              and x["soato_code"] == _r["soato_code"])
    _below = sum(1 for x in _vals if x < _v)
    _ties = sum(1 for x in _vals if x == _v)
    _pct = 100 * (_below + 0.5 * (_ties - 1)) / max(1, _n - 1) if _n > 1 else 100.0
    check(abs(float(_r["percentile"]) - round(_pct, 2)) < 0.011,
          f"benchmarking percentile formula mismatch {_iid} {_r['soato_code']}")


# --- Citations centralised (v1.2.2): full references only in Data centre ---
_idx122 = (root / "index.html").read_text(encoding="utf-8")
_lang122 = (root / "language.js").read_text(encoding="utf-8")
_bsp122 = (root / "scripts/build_static_pages.py").read_text(encoding="utf-8")
_map122 = (root / "map.html").read_text(encoding="utf-8")
# Full citation blocks must not repeat on district/static/report surfaces.
for _full in ("Citation: Ochiq Tuman project (2026). District and region reports",
              "Data compilation CC BY 4.0; code MIT; boundary GeoJSON ODbL.",
              "Compilation CC BY 4.0 with carve-outs for underlying SIAT/IMRS"):
    check(_full not in _idx122 and _full not in _lang122
          and _full not in _bsp122,
          f"v1.2.2: full citation block still repeated: {_full[:50]}")
# IMRS/CAREC full titles appear once (Data centre reference), not per panel:
# index carries the English reference item, language.js its translations.
check(_idx122.count("Impact of changing water-climate conditions") == 1
      and _lang122.count("Impact of changing water-climate conditions") == 1,
      "v1.2.2: IMRS Atlas full title must appear only in the full reference")
check('T("Source: IMRS/HSE Atlas (2026), p. 74; method pp. 7–10.")' in _idx122
      and 'T("Source: CAREC (2022), via IMRS/HSE Atlas (2026), p. 28.")' in _idx122,
      "v1.2.2: profile IMRS panels must keep short source + page")
# Sources anchor + full references/licences in the Data centre.
check('id="sources"' in _idx122
      and 'data-i18n="Sources and licences"' in _idx122
      and "openSources" in _idx122
      and 'location.hash==="#sources"' in _idx122,
      "v1.2.2: Data centre sources anchor / openSources missing")
for _ref in ("SIAT full reference", "IMRS full reference",
             "CAREC full reference", "Budget full reference",
             "Satellite full reference", "Boundaries full reference",
             "Open-Meteo UN full reference", "Licences full reference",
             "Cite Ochiq Tuman full", "Short sources line"):
    check(f'data-i18n="{_ref}"' in _idx122 or _ref == "Short sources line",
          f"v1.2.2: full reference item missing in Data centre: {_ref}")
    check(f'["{_ref}"' in _lang122,
          f"v1.2.2: translation row missing: {_ref}")
for _tok in ("© OpenStreetMap contributors", "HDX COD-AB", "pdlpad/SOATO",
             "attribution-only, not CC BY", "LICENSE-DATA.md",
             "CITATION.cff", "World Population Prospects 2024"):
    check(_tok in _idx122, f"v1.2.2: full reference token missing: {_tok}")
# Short source present in reports + discreet link on profile/map/static.
check(_idx122.count("meth+=srcLine();") == 2 and "const srcLine=" in _idx122
      and "?sector=datacentre#sources" in _idx122,
      "v1.2.2: reports must use the short sources line with anchor link")
check("./?sector=datacentre#sources" in _map122,
      "v1.2.2: map footer sources link missing")
check("srcline" in _bsp122 and "#sources" in _bsp122
      and "© OpenStreetMap contributors (ODbL)" in _bsp122,
      "v1.2.2: static pages short source + sources link missing")
# Downloads keep embedded attribution.
check("Source: SIAT district panel (data/SIAT_panel.csv)" in _idx122
      and "Cite Ochiq Tuman plus the underlying SIAT source" in _idx122,
      "v1.2.2: download attribution must be retained")



# --- Ochiq Tuman 2.0 Phases 1-3 (v1.2.3): exact-year observations ---
_idx123 = (root / "index.html").read_text(encoding="utf-8")
for _fn in ("getExactObservation", "getLatestAvailableObservation",
            "getCommonObservationYear", "getHistoricalSeries",
            "getObservationCoverage", "getComparableObservations"):
    check(f"function {_fn}" in _idx123, f"v1.2.3: observation helper missing: {_fn}")
for _tok in ('anaAgg(codes,"wage",y,true)', 'anaAgg(codes,"unemployment",y,true)',
             'anaPopSum(codes,y,true)', 'wage:"employed"',
             'unemployment:"labour_force"', 'level!=="national"',
             'coverage_lab', 'nat_mean_lab'):
    check(_tok in _idx123, f"v1.2.3: guard token missing: {_tok}")
check('anaAgg(codes,"wage",y)' not in _idx123
      and 'anaAgg(codes,"unemployment",y)' not in _idx123,
      "v1.2.3: historical chart must not carry values forward (exactOnly)")
for _doc in ("docs/IMPLEMENTATION_ROADMAP.md", "docs/STATISTICAL_AUDIT.md",
             "docs/KNOWN_LIMITATIONS.md",
             "scripts/test_analytical_observations.mjs"):
    check((root / _doc).exists(), f"v1.2.3: {_doc} missing")
# Data premise of the bug: population reaches 2026, wage/unemployment do not.
_cov = {}
for _r in panel:
    for _k in ("population", "wage", "unemployment"):
        if _r[_k] not in ("", None):
            _cov.setdefault(_k, set()).add(int(_r["year"]))
check(max(_cov["population"]) == 2026 and max(_cov["wage"]) == 2025
      and max(_cov["unemployment"]) == 2025,
      "v1.2.3: panel coverage premise changed; re-audit exact-year rules")

# --- Ochiq Tuman 2.0 Phases 4-7 ---
for _f in ("data/geography/administrative_history.csv","data/geography/district_lineage.csv",
 "data/geography/boundary_events.csv","data/geography/historical_crosswalk.csv",
 "data/geography/comparable_panel.json","DATA_DICTIONARY.md","METHODOLOGY.md",
 "REPLICATION_GUIDE.md","tests/statistical/test_integrity.py"):
    check((root/_f).exists(), f"Phase4-7: {_f} missing")
_cp=json.loads((root/"data/geography/comparable_panel.json").read_text())
check(_cp["n_comparable"]==192 and len(_cp["break_affected"])==14,"Phase4 comparable panel counts")
_reg=json.loads((root/"data/indicator_registry.json").read_text())
check(all("aggregation_method" in i and "definition_status" in i for i in _reg["indicators"]),"Phase5 registry fields")
check('aria-label="Primary"' in _idx123 and 'id="geomode"' in (root/"history.html").read_text(),"Phase6 nav / Phase4 geomode missing")

if failures:
    print("FAIL")
    for msg in failures:
        print(" -", msg)
    sys.exit(1)
print(f"OK: {len(ids)} registry indicators, {len(rows)} translation rows, "
      f"{universe} districts in {len(region_codes)} regions, "
      f"names uz-Latn/uz-Cyrl/ru/en {universe}/{universe}, kaa {kaa}/{universe}, "
      f"links/IDs/headers clean")
