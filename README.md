# Ochiq Tuman — Open District Data for Uzbekistan

A public district-level data observatory for Uzbekistan: all **206 districts
and district-level cities** in 14 regions, **135 registered indicators** (81 district-level:
75 district-measured + 6 grid-aggregated; 34 regional and 18 national
context; 2 point/current) with their sources, interactive thematic maps, historical data, a research data
centre and downloads — in **five languages**: Özbekça (Latin), Ўзбекча
(Cyrillic), Qaraqalpaqsha, Русский and English.

**Live site:** https://sobirbe.github.io/ochiq-tuman/
**Repository:** https://github.com/Sobirbe/ochiq-tuman
**Release status:** version `1.7.1` (1.0.0 released 2026-12-23, quiet
release; 1.0.1/1.0.2 add IMRS/HSE Atlas panels; 1.0.3 fixes data
errors found by the 2026-12-25 critical review, see
`docs/DATA_CORRECTIONS.md`; 1.1.0 respells Uzbek Latin to law ZRU-1184,
Ö/Ğ/Ş/Ç — Özbek, Toşkent, Çilonzor — search accepts old and new
spellings; 1.2.0 adds the socio-economic analytical report builder,
see `docs/ANALYTICAL_REPORT.md`; 1.2.1 makes locator neighbours
interactive — rich tooltip, hover/focus lift, clickable other-region
context, report neighbours switch district, static sibling links;
1.2.2 moves full citations/references/licences to the Data centre
"Sources and licences" section — district, static and report pages
keep only the short source and year beside each figure, with a
discreet link back; 1.2.3 starts Ochiq Tuman 2.0 — exact-year
historical charts with no carried-forward values, indicator-matched
aggregation weights, coverage counts, and no national
self-comparison, see `docs/STATISTICAL_AUDIT.md`; later releases up to
1.7.1 are listed in `CHANGELOG.md`). See `CHANGELOG.md` and `version.json` for the
machine-readable version record.

Ambition, honestly qualified: **every publicly available district
indicator, with its source** — every indicator that is publicly available,
legally reusable and documented well enough to trust.

## Honest-geography principles

Completeness means every dataset at its honest geography, never every
dataset squeezed to districts. Every indicator carries a spatial-support
class, shown as a badge in the interface:

1. **District measured** — published at district level; choropleth, ranking
   and district comparison are legitimate.
2. **District aggregated from grid** — satellite/model grids aggregated over
   district polygons; native resolution, aggregation method and
   within-district spread are stated.
3. **Point/station** — a value at reference coordinates (for example current
   Open-Meteo temperature/PM2.5); never interpolated across a district.
4. **Regional context** — published only at region level; shown in a labelled
   regional panel and shaded on region polygons, never copied into districts
   or used to rank them.
5. **National context** — benchmarks and context only.

Further rules enforced in code and in `scripts/check_site.py`:

- Missing stays missing, never zero. Placeholder all-zero years/series are
  dropped and documented (district agriculture output, housing area per
  capita from 2019, sewage 2010–2015).
- Official, derived, secondary, modelled, projected and real-time values are
  labelled as such and never silently mixed or spliced. Historical ACAG
  PM2.5 is not comparable with current Open-Meteo/CAMS PM2.5.
- Nominal (current-price) values are labelled nominal; nominal growth is
  not real growth. Allocated Open Budget funds are not executed spending;
  approved budgets (plans) are not execution.
- Regional GRP is never substituted for district GRP; district GRP is not
  published and is recorded as a gap (`docs/GAPS.md`).
- Boundary changes are flagged, not smoothed: the administrative-history
  crosswalk (`data/admin_crosswalk.json`, 20 events) marks series breaks.
- Projections are dashed, banded and labelled "projection — not observed";
  the composite index publishes components, weights and sensitivity rank
  ranges and never replaces its components.
- Karakalpak district names are not invented: they are filled for Karakalpakstan only (17/206, source in `data/district_names.json`); the rest remain null until
  a verified source and native review exist; the Karakalpak interface falls
  back to Uzbek Latin district names.

## What is on the site

- `index.html` — calm landing for first-time visitors (one sentence, search,
  national map, three entry tasks: look at a district / explore an indicator /
  download the data); deep links and returning visitors go straight to the
  district profile. Reach a district by multi-script search (Uzbek
  Latin/Cyrillic, Karakalpak, Russian, English, SOATO code, former names),
  region→district picker, or map click. Header: the district among its region
  siblings, national inset, five headline variables (population, area,
  density, current PM2.5, current temperature — no GRP per capita). One tab
  row (Option D, approved 2026-12-23) — Overview · People · Economy & work ·
  Housing & services · Environment · Budget · Region — only the chosen tab
  visible; old `?sector=` values (air/land/heat-water/housing/regional) are
  kept as aliases. Overview is cut down to the composite index and highlights
  with benchmarking context; People holds population trend/projection,
  education, health, mahallas and administrative history; Budget holds public
  finance and Open Budget context (regional/national, labelled — no invented
  district budgets); regional-context rows stay together in Region. The
  research data centre with research tools sits below the profile.
- `map.html` — thematic maps for 114 catalogue indicators: quantile /
  equal-interval / Jenks / standard-deviation / diverging classification,
  fixed breaks across years, colourblind-safe toggle, year slider and
  animation, ranking, distribution, trend, Tashkent inset, district zoom,
  CSV/PNG export with attribution. District colours only where district
  data honestly exist.
- `history.html` — historical explorer: indicator, two districts, year
  range, chart, table, CSV download.
- `language.js` — five-language interface (533 translation rows).
  Definitions for all 135 indicators are drafted in five languages and
  flagged native-review-pending (Karakalpak first); see
  `docs/LANGUAGE_QA.md`, `docs/GLOSSARY.md`.

## Data

The research data centre (foot of `index.html`, `#datacentre`) catalogues
**26 datasets** with five-language names, geography, years, row counts,
formats, sizes, SHA-256 checksums, sources and licences
(`data/data_manifest.json`), a codebook for all 135 indicators
(`data/codebook.csv` / `.json`), and an Excel workbook
(`data/ochiq_tuman.xlsx`, 10 sheets). Static files double as the API:
`/data/<file>`, `?soato=&lang=` profile deep links, map deep links; see
`docs/DATA_CENTRE.md`.

Principal files: `data/SIAT_panel.csv` / `data/SIAT_dictionary.csv`
(official SIAT district panel, 206 units by SOATO and year; district series
verified to start 2010, population to 2026, most series to 2025;
`data/SIAT_long.csv` is internal and unpublished);
`data/indicator_registry.json` (theme, tier, spatial support, unit,
polarity, quality flag, source URLs, calculation, licence, coverage, update
path, five-language labels and drafted definitions);
`data/district_names.json` (SIAT classifier names, region membership;
Karakalpak pending); context/derived files `historical_context`,
`economy_context`, `social_context`, `finance_context`,
`openbudget_context`, `environment_official`, `environment_satellite`,
`pm25_district_2015_2024`, `environment_dashboard`, `thematic_maps`,
`population_projections`, `inequality`, `benchmarking`, `composite`,
`mahalla_index`, `admin_crosswalk`. Boundaries
(`data/district_maps.geojson`) and area (`data/district_area.json`) are
generated in deployment from `data/boundary_source.geojson` — an
OpenStreetMap/HDX/pdlpad planar partition (`docs/BOUNDARIES.md`): 205
research groups (Namangan city + district combined), **not official
boundaries**.

Gaps — district GRP, district budgets/Open Budget projects, district
schools/teachers/preschool, pre-2010 district data, household inequality,
Karakalpak district names — are in `docs/GAPS.md` with exact next steps. A
gap is documented, never filled by invention.

## Sources, attribution and licences

| Source | Used for | Terms |
|---|---|---|
| SIAT / stat.uz (National Statistics Agency) | District panel, classifier names, environment/economy/social series, national context from 1991, central-budget COFOG expenditure | Official aggregate statistics reusable with attribution (`docs/DATA_POLICY.md`); cite SIAT/stat.uz and the dataset |
| Ministry of Economy and Finance (gov.uz/imv) | Regional local-budget execution 2018, 2023 | Official published execution data, reused with attribution |
| Murtozaeva 2026 (AJSHR), compilation of openbudget.uz statistics | Open Budget seasons 2023-1–2025-2; regional allocations 2026-1 | CC BY 4.0; flagged `secondary`. Portal blocks automated access; nothing scraped |
| Ochiq Mahalla layers | ACAG V6.GL.03 PM2.5, Sentinel-2 vegetation, Landsat LST, GHSL built-up/population, TerraClimate deficit, mahalla index | CC BY 4.0, provider terms apply; modelled, not measured; ACAG DOI unverified, stated |
| OpenStreetMap contributors; HDX COD-AB (OCHA); pdlpad/SOATO | Research boundaries and area (`docs/BOUNDARIES.md`) | ODbL (boundary GeoJSON derivative) + CC BY-IGO + CC BY 4.0; not official boundaries |
| Open-Meteo (incl. CAMS) | Current temperature/PM2.5 at reference coordinates | Open-Meteo terms; attribution in UI; modelled point values |
| OpenStreetMap contributors | Map tiles; district boundary relations | ODbL; attribution on map and in `docs/BOUNDARIES.md` |
| lex.uz / president.uz, SIAT notes, secondary reports | Administrative crosswalk (20 events) | Confidence labelled per event |
| IMRS/HSE Atlas (2026); CAREC Country Risk Profile (2022) via Atlas | Adaptation rating (p. 74); census/flood/urban context (pp. 28, 52–54) | Transcribed **with attribution — attribution is not a licence**; no CC BY claimed over Atlas tables (`LICENSE-DATA.md`) |
| UN WPP 2024 | National projection context | Context only; gap vs SIAT base stated |
| Derived by Ochiq Tuman | Benchmarking, inequality, composite, projections, codebook, manifest, workbook | Cite Ochiq Tuman **and** the underlying source; methods in `docs/BENCHMARKING.md`, `docs/INEQUALITY.md`, `docs/COMPOSITE.md`, `docs/PROJECTIONS.md` |

No licence is claimed over official/third-party data beyond these terms.
Supplementary mixed-source data stay unpublished until terms are verified.

**Project licences (confirmed 2026-12-23):** the Ochiq Tuman data
compilation — registry, codebook, derived tables and documentation — is
**CC BY 4.0** (`LICENSE-DATA.md`) — compilation only, with explicit
carve-outs: SIAT and IMRS/CAREC values are attribution-only, not
CC BY, and are not relicensed; cite "Ochiq Tuman project" and the
underlying source of each figure. Site and build **code is MIT**
(`LICENSE`). The boundary GeoJSON remains an **ODbL** derivative of
OpenStreetMap (with CC BY-IGO HDX and CC BY 4.0 components), labelled in
the data-centre manifest; third-party source terms above still apply to
their data.

## How to cite

> Ochiq Tuman project (2026). Ochiq Tuman — Open District Data for
> Uzbekistan. District-level data observatory: 206 districts, 135
> registered indicators (81 district-level). Version 1.7.1, data as of 25 December 2026.
> https://sobirbe.github.io/ochiq-tuman/ (repository:
> https://github.com/Sobirbe/ochiq-tuman)

Also cite the underlying source of each figure, with year, unit and
spatial-support class from the codebook. `CITATION.cff` is the
machine-readable form; its author is the project name (the site carries
no personal author credit).

## Run locally

```sh
python3 -m http.server 8000   # open http://localhost:8000/
```

`data/district_area.json` / `data/district_maps.geojson` are deployment
build outputs (`scripts/build_boundaries.py`,
`scripts/validate_map_crosswalk.py`, `scripts/build_area.py`; needs
`shapely`, `pyproj`), so locator/area/map layers need them locally. All catalogue data files deploy under `/data/`; some are embedded or
lazy-fetched for performance (`docs/PERFORMANCE.md`).

## Build scripts (order)

Builders are idempotent and preserve registry definitions on re-run
(Phase 14.0). Network builders fetch SIAT; mahalla builders need
ochiq-mahalla inputs (not vendored). Full refresh:

1. SIAT pipeline: `monitor_siat.py`, `download_siat_series.py`,
   `normalize_siat.py`, `recalculate_siat.py`, `compare_siat.py`,
   `stage_siat_update.py` (see `docs/MAINTENANCE.md`).
2. Inventories/admitted series: `build_siat_environment.py` (7.1),
   `build_siat_economy.py` (8.2), `build_siat_social.py` (8.3),
   `build_historical.py` (8.0), `build_admin_history.py` (8.1),
   `build_public_finance.py` (9.0), `build_open_budget.py` (9.1).
3. Modelled layers: `build_pm25_district.py` (7.0),
   `build_satellite_environment.py` (7.2), `build_mahalla_index.py` (11.1,
   source-path arguments required).
4. Derived: `build_projections.py` (10.0), `build_inequality.py` (10.1),
   `build_benchmarking.py` (10.2), `build_composite.py` (10.3).
5. Presentation: `build_environment_dashboard.py` (7.3),
   `build_thematic_maps.py` (11.0), `build_definitions.py` (13.1),
   `build_data_centre.py` (12.0 — run last; codebook/workbook/manifest
   checksums).
6. Boundaries (deployment): `build_boundaries.py`,
   `validate_map_crosswalk.py`, `build_area.py`.

## Checks and QA

```sh
python3 scripts/check_site.py
node --check language.js   # inline scripts checked by check_site.py
```

Validates registry vs dictionary/panel, translations, honest-geography
leakage guards, embedded copies vs files, definitions, manifest checksums,
links, IDs, CSV headers. Full audit: `docs/QA_REPORT.md` (Phase 14.0);
mobile: `docs/MOBILE_QA.md`. Real-device and live verification of the stack
remain open (`docs/RELEASE_CHECKLIST.md`).

## Roadmap and documents

`docs/ROADMAP.md` (phases 1.0–15.0, honest status: 8.3–15.0 implemented
locally, pending merge/live) · `PROJECT_PROGRESS.md` · `CHANGELOG.md`
(7.0–15.0) · `docs/GAPS.md` · `docs/MAINTENANCE.md` ·
`docs/RELEASE_CHECKLIST.md` · method docs (`PROJECTIONS`, `INEQUALITY`,
`BENCHMARKING`, `COMPOSITE`, `THEMATIC_MAPS`, `MAHALLA_INTEGRATION`,
`DATA_CENTRE`, `RESEARCH_TOOLS`, `ADMIN_HISTORY`) and source inventories
(`SIAT_*_INVENTORY`, `HISTORICAL_INVENTORY`, `PUBLIC_FINANCE_INVENTORY`,
`OPEN_BUDGET_INVENTORY`) under `docs/`.

## Contributing and corrections

Corrections welcome: a wrong figure with its source, a name/translation fix
(Karakalpak native review first), a verified Karakalpak name source, an
official act text for a secondary-report crosswalk event, or a new district
series passing the admission test in `docs/GAPS.md`. Include indicator,
district (SOATO), year, published and expected values, source URL.

Contact: GitHub issues at https://github.com/Sobirbe/ochiq-tuman/issues
— no personal contact details are published.

## Checks and sensitivity

`python3 scripts/check_site.py`, `python3 scripts/check_baseline.py` (fails if territories, indicators, observations or composite ranks change), `node scripts/test_analytical_observations.mjs`, `python3 -m pytest tests/statistical`, and `python tests/browser/navigation.py <url>`. Composite sensitivity: `docs/COMPOSITE_DIAGNOSTICS.md`, `docs/HEALTH_DOMAIN_SENSITIVITY.md`.

