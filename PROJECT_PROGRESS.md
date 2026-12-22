# Ochiq Tuman — project progress

Live site: https://sobirbe.github.io/ochiq-tuman/ (GitHub Pages, deployed
from `main`). Roadmap and guardrails: `docs/ROADMAP.md`. Gaps register:
`docs/GAPS.md`. Indicator registry: `data/indicator_registry.json`.

## Principles

- National Statistics Agency (stat.uz / SIAT) is the authority for
  administrative units and changes; observations join by SOATO and year,
  preserving original codes and source provenance.
- Missing values remain null, never zero; regional GRP is never substituted
  for district GRP (district GRP is not published — see `docs/GAPS.md`).
- Every indicator carries a spatial-support class; regional/national figures
  are context, never copied into districts. See `docs/ROADMAP.md`.
- Languages: O‘zbekcha (Latin), Ўзбекча (Cyrillic), Qaraqalpaqsha, Русский,
  English. Karakalpak labels await native review (Phase 13.1).
- "Implemented" = built, comprehensive browser/mobile testing still owed.
  "Verified"/"Completed" only after checks have actually run.

## Phase status

| Phase | Development area | Status |
|---|---|---|
| 1.0 | District-level database foundation | Completed |
| 1.1 | Official SIAT data collection | Completed |
| 1.2 | Administrative classification and SOATO codes | Completed |
| 1.3 | District boundary preparation | Completed |
| 2.0 | Website and GitHub Pages infrastructure | Completed |
| 2.3 | Interactive district maps | Implemented |
| 2.4 | Territory and population density | Implemented |
| 3.0 | Current weather and PM2.5 | Implemented |
| 4.0 | Historical visualization and district comparison | Implemented |
| 5.0 | Five-language interface | Refinement in progress |
| 5.2 | GitHub infrastructure modernization | Completed |
| 6.0–6.6 | Automated SIAT retrieval infrastructure | Completed |
| 6.7 | Statistical normalization and reproducibility | Verified |
| 6.8 | Automated statistical update pipeline | Implemented |
| 6.8.1 | Update staging and regression testing | Review in progress |
| 7.0 | Historical air pollution | Implemented — population-weighted PM2.5 exposure 2015–2024, 204 districts + Namangan combined group; browser/mobile QA pending |
| 7.1 | Official environmental statistics | Implemented — SIAT section 3 inventoried (74 datasets); 5 district indicators + regional/national context published; browser/mobile QA pending |
| 7.2 | Satellite environmental indicators | Implemented — Sentinel-2 vegetation + change, Landsat summer LST (population-weighted, coverage-gated), GHSL built-up share, TerraClimate water deficit from Ochiq Mahalla layers; browser/mobile QA pending |
| 7.3 | Environmental dashboard | Implemented — `map.html` dashboard over all 19 environmental registry indicators: choropleth, ranking, trend, distribution, current point conditions; spatial supports never mixed; headless desktop/mobile screenshots checked, comprehensive browser/mobile QA pending |
| 8.0 | Historical data expansion | Implemented — inventory in `docs/HISTORICAL_INVENTORY.md`: SIAT district series verified to start 2010 (wage 2017, services 2020); national-context population/births/deaths published from 1991; district pre-2010 catalogued as gap (GESIS ZA8463 academic-only, yearbooks print/paywalled); crosswalk seed `data/admin_crosswalk.json` (13 formations, 14 flagged series breaks); browser/mobile QA pending |
| 8.1 | Administrative history | Implemented — `data/admin_crosswalk.json` v2: 20 events (12 formations, 5 boundary transfers, 2 renames, 1 merger; 11 official-act, 1 SIAT-note, 8 secondary-report), 13/14 flagged breaks explained + Yangihayot 2022 partial, Ko‘kdala corrected to legal 2022; Overview timeline, population-chart break markers, To‘ytepa/Bo‘z search aliases; `docs/ADMIN_HISTORY.md`; browser/mobile QA pending |
| 8.2 | Additional economic indicators | Implemented — SIAT section 1 inventoried (507 annual datasets geography-verified); 12 district economy series in panel (nominal labelled current prices, unformed-district zeros as missing), regional GRP/agriculture context in Region sector, grouped latest statistics; district GRP remains a gap, district agriculture excluded as all-zero placeholder; browser/mobile QA pending |
| 8.3–15.0 | Roadmap phases | Not started — see `docs/ROADMAP.md` |

Implemented website features still require comprehensive browser and mobile
testing.

## Log

### 2026-12-22 — Phase 6.7.6
- Offline run 51069299094 passed; pinned source archive 17550016034 verified.
- 18 raw series, 206 matching codes per series, 56,856 raw observations.
- 17 formulas reproduced: 27547 exact, 24160 rounding-compatible, zero
  reported differences or baseline omissions; 3 new candidates (water,
  retail, services).
- Not yet certified for publication: independently verify source units
  (especially beds and age65), historical zero placeholders, and three new
  candidates. Baseline unchanged.

### 2026-12-22 — Foundations slice (5.0 refinement, registry, roadmap)
- `docs/ROADMAP.md` (23 remaining phases retained) and `docs/GAPS.md` added.
- `data/indicator_registry.json`: 17 SIAT core indicators + current
  temperature/PM2.5 context indicators (GRP per capita removed from the
  headline set; gaps register only), with tier, spatial-support class,
  polarity, source, computed coverage and five-language labels.
- Language refinement: fixed mismatched/untranslated strings, localised
  numbers/dates across profile, history and map, `?lang=` URL state with
  localStorage persistence, localised aria labels and page titles.
- `scripts/check_site.py` added (registry, translations, links, IDs, CSV
  headers).
- 6.8.1 review: staging script reviewed; findings in the PR description.
- Next: Phase 7.1 official environmental statistics from SIAT
  after provenance/aggregation/licence verification.

### 2026-12-22 — District selection and locator slice
- `data/district_names.json`: official SIAT SOATO-classifier names for all
  206 districts in Uzbek Latin/Cyrillic, Russian and English, with verified
  region membership (SOATO prefix; 14 regions, counts sum to 206).
  Karakalpak district names remain null — documented gap, never invented.
- Profile selection three ways: multi-script type-to-search (+ SOATO),
  region-then-district picker, national-map click; regional locator map
  with national inset and clickable sibling districts above the headline
  variables (population, area, density, PM2.5, temperature; no GRP card).
- Names are also embedded in `index.html` because the Pages workflow copies
  only named files; `scripts/check_site.py` verifies the embedded copy
  against `data/district_names.json`.

### 2026-12-22 — Phase 7.1 official environmental statistics
- SIAT section 3 (Environment and ecology) fully inventoried:
  `docs/SIAT_ENV_INVENTORY.md` — 74 datasets, 16 district-level,
  38 regional, 20 national. True ecology (emissions, protected areas,
  forest, waste) is regional-only; water withdrawal national-only.
- Published district indicators: sewage, natural gas, hot water and
  heating provision (% of dwellings),
  all 206 districts (`data/environment_official.csv`, reproducible via
  `scripts/build_siat_environment.py`).
- Regional context panel on the profile (emissions, protected areas,
  forest, waste) labelled as regional figures, never district values.

### 2026-12-22 — Phase 7.3 environmental dashboard
- `map.html` is now the environmental dashboard (the Pages workflow copies
  only named files, so no new page): indicator picker across all 19
  environmental registry entries, year picker, district picker, Leaflet
  choropleth, ranking table, distribution summary + histogram, trend vs
  median, and current Open-Meteo temperature/PM2.5 for the selected
  district as a separate point panel.
- Spatial support enforced in data and UI: district choropleths/rankings
  only for `district_measured` (206 districts; Namangan polygon grey
  because its two districts have separate official values) and
  `district_aggregated_grid` (205 map groups, Namangan combined, LST
  missing for 28 groups); regional values coloured by region area and
  ranked over 14 regions; national water withdrawal uncoloured;
  current point values never spliced with historical PM2.5.
- `scripts/build_environment_dashboard.py` generates
  `data/environment_dashboard.json` from the published Phase 7.0–7.2
  files and embeds an identical copy in `map.html`;
  `scripts/check_site.py` verifies embedded == file, registry key sets,
  geography-key leakage, LST missing count, and `node --check` on every
  inline script (Phase 7.1 script-break regression guard).
- Headless Chromium screenshots (desktop + mobile, English/Karakalpak/
  Russian) checked locally with the live GeoJSON; OSM tiles and
  Open-Meteo were unreachable from the headless sandbox, so tile/current
  rendering on the live site still needs a visual glance.

### 2026-12-22 — Map-improvements slice (presentation only)
- Homepage environmental tiles (PM2.5 exposure, vegetation, surface
  temperature, sewage, regional emissions) deep-link into the dashboard
  with indicator/district/year/language preset; spatial-support badge and
  latest year/period on each tile.
- Small multiples on `map.html`: miniature choropleths for all 16 mappable
  environmental indicators (district maps for district supports, region
  maps for regional context; national/point skipped), each with legend
  strip, range, unit and year; click loads the full dashboard.
- Profile mini-maps: every environmental figure (PM2.5, official,
  regional/national context, satellite) carries a tiny national
  choropleth with the selected district/region outlined and a legend
  strip; click deep-links to the dashboard. Missing regional values now
  show as "—" instead of the row disappearing.
- Every environmental indicator has its own distinct semantic colour
  ramp (vegetation greens, PM2.5 blues/purples, LST oranges/reds, water
  blues, built-up greys, diverging brown–teal centred on zero for
  vegetation change), identical across dashboard, small multiples, tiles
  and profile mini-maps; `scripts/check_site.py` enforces coverage,
  distinctness and cross-page consistency.
- Choosing a district on the map (click, picker, ranking, deep link)
  smoothly zooms to mostly that district with muted neighbours visible,
  without page scroll or layout change; "Reset map" returns to the
  country view. Verified headlessly (large Kungrad district zoom 6.5,
  tiny Yunusabad zoom 11, scroll position and map height unchanged,
  reset and deep-link zoom) with desktop/mobile screenshots in
  English/Karakalpak/Russian. Comprehensive browser/mobile QA still
  pending.

### 2026-12-22 — Environmental sector-row navigation

- Single-row sticky sector bar on the homepage/profile (`index.html`) and
  the environmental dashboard (`map.html`), RemitWatch-style: five
  sectors in one row in all five languages (compact labels, no wrapping;
  horizontally scrollable single row on mobile, no page overflow).
- Sectors group all 19 environmental indicators exactly once
  (checker-enforced): Air (PM2.5 exposure, current PM2.5), Land
  (vegetation, vegetation change, built-up), Heat & water (summer LST,
  climatic water deficit, national water withdrawal, current
  temperature), Housing (sewage, gas, hot water, heating), Region
  (emissions, protected areas, forest, solid waste, recycling, waste
  collection points — regional context only, never district values).
- Profile environment content regrouped into five same-page sector
  sections with centred headings; sector click jumps to the section,
  active sector highlighted (scroll-spy), `?sector=` + `#sector-…` URL
  state, language preserved.
- Dashboard sector click filters the indicator picker and small
  multiples to that sector and loads its first indicator; `?sector=`
  deep links and indicator deep links select the matching sector.
- Verified headlessly (desktop + mobile, all five languages): one-row
  fit with no page overflow, sector click filtering/jumping, URL state,
  no console errors. Comprehensive browser/mobile QA still pending.

### 2026-12-22 — Cleaner layout (approved wireframe)

- Sobir judged the accumulated layout messy; homepage tiles, stacked
  sector sections and scroll-spy were deleted. One top row (logo,
  district search, language), district header with locator and five
  headline variables, then one sector tab row — Overview · Air · Land ·
  Heat & water · Housing · Region — with only the chosen sector visible.
  Overview holds the population trend, latest statistics table and
  map/history links. All 19 environmental indicators remain exactly
  once (checker-enforced); mini-maps, distinct colours, honest
  geography and district zoom preserved.
- Map page carries the identical sector row; Overview there links back
  to the district profile (the dashboard has no overview content).
- Tab switches keep scroll position, push `?sector=` URL state, and
  back/forward restores the sector. Verified headlessly desktop +
  mobile in English/Uzbek/Russian/Karakalpak (one-row fit, one visible
  panel, no scroll jump, no console errors). Comprehensive
  browser/mobile QA still pending; live tiles/current values deserve a
  glance on a real phone.
