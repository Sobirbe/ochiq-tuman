# Ochiq Tuman — project progress

Live site: https://sobirbe.github.io/ochiq-tuman/ (GitHub Pages, deployed
from `main`). Roadmap and guardrails: `docs/ROADMAP.md`. Gaps register:
`docs/GAPS.md`. Indicator registry: `data/indicator_registry.json`.

## 2026-12-31 · Brief "Oçiq Tuman 2.0": priority items

Done and published: national homepage at the root URL with resume link, compare action and footer; baseline regression check in the deploy; equal-weight rank shown with scenario range; weighting and health-domain sensitivity (scripts, results, `docs/HEALTH_DOMAIN_SENSITIVITY.md`); up to five districts in comparison with views, benchmarks and break warnings; long-format panel; deploy check for catalogued files; translation, apostrophe-search, layout-shift and 320px fixes; SOATO and copy link on profiles.

Open: profile and map speed targets (docs/PERFORMANCE.md); separate Health and Education profile sections; native translation review, including the new profile and report labels; Karakalpak district names outside Karakalpakstan; official boundaries; physician 2025 change unexplained; field data, screen-reader and full keyboard audit not done (no skip link).

Checks: `check_site.py`, `check_baseline.py`, `test_analytical_observations.mjs`, `tests/statistical`, `tests/browser/navigation.py`.

## 2026-12-30 · Navigation and readability

- Added shared navigation with SOATO and language links across profiles,
  maps and comparison. Search now waits for an explicit district choice.
- Profiles show four key figures, indicators and population history first.
  Reports, neighbouring maps, benchmarks and analysis open on demand.
  Maps start with population. Advanced settings and gallery remain available.
- Separated downloads, indicator codebook, tools and sources. Paginated the
  two catalogues and stacked cells for narrow screens. Regenerated the stale
  workbook and updated its manifest entry without changing observations.
- Verified with check_site.py, statistical integrity and analytical observation
  tests, plus Chromium desktop and mobile flows. Repeat the navigation check
  against a staged site with tests/browser/navigation.py. Karakalpak district
  names still use the existing Uzbek fallback.

## Principles

- National Statistics Agency (stat.uz / SIAT) is the authority for
  administrative units and changes; observations join by SOATO and year,
  preserving original codes and source provenance.
- Missing values remain null, never zero; regional GRP is never substituted
  for district GRP (district GRP is not published — see `docs/GAPS.md`).
- Every indicator carries a spatial-support class; regional/national figures
  are context, never copied into districts. See `docs/ROADMAP.md`.
- Languages: Özbekça (Latin), Ўзбекча (Cyrillic), Qaraqalpaqsha, Русский,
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
| 8.1 | Administrative history | Implemented — `data/admin_crosswalk.json` v2: 20 events (12 formations, 5 boundary transfers, 2 renames, 1 merger; 11 official-act, 1 SIAT-note, 8 secondary-report), 13/14 flagged breaks explained + Yangihayot 2022 partial, Kökdala corrected to legal 2022; Overview timeline, population-chart break markers, To‘ytepa/Bo‘z search aliases; `docs/ADMIN_HISTORY.md`; browser/mobile QA pending |
| 8.2 | Additional economic indicators | Implemented — SIAT section 1 inventoried (507 annual datasets geography-verified); 12 district economy series in panel (nominal labelled current prices, unformed-district zeros as missing), regional GRP/agriculture context in Region sector, grouped latest statistics; district GRP remains a gap, district agriculture excluded as all-zero placeholder; browser/mobile QA pending |
| 8.3 | Social infrastructure | Implemented locally 2026-12-23, stacked branch, not merged/live (approval card timed out overnight) — SIAT section 2 (Social sphere + Living standards) inventoried (873 annual datasets geography-verified: 43 district, 220 regional, 602 national); 25 district social series in panel (derived pupils 2013–2024, hospitals/doctors/beds, vaccination, disease incidence, housing stock/room composition incl. Phase 7.1's 11 series, commissioned school/hospital/polyclinic/water/gas), 12 regional context series in Region sector (preschool coverage, schools, teachers, libraries, parks, pensions, poverty, income, crimes — schools/teachers/preschool regional-only in SIAT); placeholder all-zero years dropped (pupils 2025, vaccination 2023, incidence 2024, housing totals 2019–2025 discontinued at 2018, 200/206 districts); grouped Education/Health/Housing latest statistics; browser/mobile QA pending |
| 9.0 | Public finance | Implemented locally 2026-12-23, stacked on 8.3, not merged/live — sources inventoried (`docs/PUBLIC_FINANCE_INVENTORY.md`): SIAT catalogue 3,277 leaves, 8 budget-named all national, no district/regional budget dataset; OpenBudget execution data blocked to automated access (403, no documented API/bulk export); data.egov.uz stale; kengash approved budgets are plans, not execution. Published: regional local-budget executed revenue/expenditure/transfers 2018+2023 (MEF gov.uz/imv, sparse as published) + derived own-coverage, transfer share, expenditure per capita (SIAT panel population base) in Region sector; national budgetary central-government education/health expenditure 2016–2025 (SIAT 4774/4771, COFOG sum, coverage-break flagged) in Overview; nominal labelled; district budgets remain a documented gap; browser/mobile QA pending |
| 9.1 | Open Budget integration | Implemented locally 2026-12-23, stacked on 9.0, not merged/live — openbudget.uz blocks automated access (robots 403, bot check; no documented API/bulk export/data.egov.uz set found; nothing scraped or bypassed), kengash winner lists are per-district documents. Published from CC BY scholarly compilation of portal statistics (Murtozaeva 2026, quality flag `secondary`, cross-checked vs official reporting): national season aggregates 2023-1..2025-2 (proposals, rejected, winners, funds formed, winning value = allocation not execution, utilisation; 2024-2 >100% flagged; votes by season not published — not in compilation) in Overview, regional allocated funds + per capita 2026 season 1 in Region sector; nominal labelled; district/mahalla projects remain a documented gap with Sobir-side browser check + draft MEF request in `docs/OPEN_BUDGET_INVENTORY.md`; browser/mobile QA pending |
| 10.0 | Demographic projections | Implemented locally 2026-12-23, stacked on 9.1, not merged/live — exponential trend projection, base 2026 (206 districts, total 39,023,600) to 2035: district mean log growth 2016–2026 (window from last admin break if later, break intervals excluded, flagged) clipped [−2%,+4%] and shrunk g=0.5·district+0.3·region+0.2·national (national 1.913%/yr); low/high g∓0.5pp; Overview chart dashed central + shaded band, 2030/2035 scenario table, "projection — not observed" in five languages, never spliced into panel; backtests published (2021→2026 MAPE 1.67%, median APE 1.33%, bias −1.13%, band coverage 83.7%; 2016→2026 MAPE 2.72%); national central 2030 42,134,000 / 2035 46,381,300 vs UN WPP 2024 medium 40,248,241 / 43,175,102 stated as context (different base); not cohort-component — no district age–sex structure in panel, documented in `docs/PROJECTIONS.md`; browser/mobile QA pending |
| 10.1 | Regional inequality analysis | Implemented locally 2026-12-23, stacked on 10.0, not merged/live — derived only from published district data (panel + Phase 7.1 sewage/gas; industry per capita derived stated): 13 indicators × year × national/14 regions (2,805 records) with population-weighted + unweighted Gini/CV, p90/p10, named extremes, top-decile concentration, population-weighted Theil decomposed between/within regions (identity checker-verified), sigma trends and beta convergence excluding admin-break districts with including-breaks sensitivity; nominal series only as within-year ratios; Region-sector region-vs-country table + wage-Gini trend chart, "district inequality is not household inequality" in five languages; latest weighted Gini highest industry per capita 0.620 (2025), services per capita 0.575, lowest unemployment 0.059, water share 0.131, wage 0.185 and rising since 2017 (0.136→0.185, no beta convergence); `docs/INEQUALITY.md`; browser/mobile QA pending |
| 10.2 | District benchmarking | Implemented locally 2026-12-23, stacked on 10.1, not merged/live — derived only from the published panel: all 54 panel indicators × 206 districts at latest observed year (11,101 records, `data/benchmarking.csv/.json`) with competition rank (1 = highest, among same-year observed only, missing stays missing), mid-rank percentile, region/national averages (population-weighted for rates/shares/per-capita, employment-weighted wage, simple district means for counts/totals; simple means published alongside for audit), index national = 100 where meaningful (never net migration), peer-group median from transparent typology (cities 31, Tashkent city districts 12, districts ≥200k 67 / 100–200k 61 / <100k 35 by 2026 population, full membership in JSON); profile Overview grouped stats show a compact context line per indicator and headline population shows its rank, higher-worse flagged in five languages, sector layout unchanged; client-side recomputation from panel + embedded peer/weight/polarity map, checker recomputes every CSV row; registry 121 indicators; `docs/BENCHMARKING.md`; browser/mobile QA pending |
| 10.3 | Composite development indicators | Implemented locally 2026-12-23, stacked on 10.2, not merged/live — 18 published district components in 4 equal-weight domains (economy & work / health / housing & utilities / environment, weights provisional pending Sobir's decision), mid-rank percentile 0–100 polarity-adjusted, missing never imputed (≥half domain components; ≥3 domains + ≥14/18 components; Namangan city+district environment missing, scored on 3 domains); all 206 districts scored, top Urganç şahri 79.80, bottom Qamaşi tumani 21.53; sensitivity equal-indicator ρ=0.992, economy-heavy 0.980, environment-heavy 0.956, leave-one-domain-out 0.909–0.957 with per-district rank range; Overview block with score/rank/domain bars/component percentiles, relative-not-welfare in five languages, sector layout unchanged; `data/composite.csv/.json`, checker recomputes scores/ranks/sensitivity; registry 128 indicators; `docs/COMPOSITE.md`; browser/mobile QA pending |
| 11.0 | Advanced thematic maps | Implemented locally 2026-12-23, stacked on 10.3, not merged/live — map.html catalogue 114 indicators in 11 theme groups (54 panel district series lazy-loaded from data/SIAT_panel.csv, 19 environmental with sector row/small multiples unchanged, 35 regional/national context series embedded, composite score+4 domains, central projection 2027–2035 badged not observed; inequality/benchmarking meta-indicators, composite rank/range, low/high scenarios excluded documented); honest geography enforced (district colours only district-measured/aggregated, regional ranks 14, national uncoloured 1 row, point values no choropleth); classification quantile default/equal-interval/Jenks exact DP/std-dev/diverging centred, fixed breaks across years default on, colourblind-safe ColorBrewer toggle, year slider + play/pause animation, CSV export with metadata header and PNG export (1400×920, legend/inset/source/boundary attribution), Tashkent city inset clickable (cartogram deferred documented), GeoJSON loads independently of Leaflet CDN; map.html 171,369 → ~341,700 B; `data/thematic_maps.json` + `scripts/build_thematic_maps.py`, checker verifies catalogue=registry partition and values vs sources; `docs/THEMATIC_MAPS.md`; browser/mobile QA pending |
| 11.1 | Ochiq Mahalla integration | Implemented locally 2026-12-23, stacked on 11.0, not merged/live — profile Overview mahalla block: count + modelled PM2.5 2024 / vegetation summer-2025 within-district ranges (embedded summary), searchable name list lazy-fetched from `data/mahalla_index.json` (9,471 mahallas, 205 district groups, Namangan city+district combined 168 labelled, never split; every mahalla in exactly one group, checker-enforced), each name deep-links to `ochiq-mahalla.fly.dev/mahalla/<id>?lang=` (verified live 2026-12-23: sitemap IDs exactly this dataset, sample 200; retired /mahalla index and /tuman/<code> redirect home and are not linked; no CORS on passport JSON so index is published here); boundaries predate 2025 mergers/not cadastral stated in five languages, names as sourced (Latin only); registry 129 indicators (`mahalla_count`, excluded from thematic catalogue documented); reverse-link spec for ochiq-mahalla in `docs/MAHALLA_INTEGRATION.md` (that repo not edited); `data/mahalla_index.json/.csv` await Sobir workflow copy-line addition, fallback link meanwhile; browser/mobile QA pending |
| 12.0 | Research data centre | Implemented locally 2026-12-23, stacked on 11.1, not merged/live — section in index.html reachable from top row (no new page, sector layout unchanged), catalogue lazy-loaded from `data/data_manifest.json` with search/format filter in five languages: 24 datasets (panel, dictionary, codebook, names, crosswalk, historical/economy/social/finance/openbudget context, environment official/satellite/PM2.5/dashboard, thematic catalogue, projections, inequality, benchmarking, composite, mahalla index, GeoJSON boundaries, district area, Excel workbook, manifest) each with five-language name, geography/spatial support, years, rows, per-file format/size/sha256/updated, source, licence/attribution, documentation; deployed-as-file vs pending-deploy marked honestly (pending files link raw GitHub), `data/SIAT_long.csv` excluded documented; `data/codebook.csv/.json` all 129 indicators (unit/polarity/support/quality/calculation/coverage/source, definitions pending Phase 13.1 flagged, none invented) with searchable codebook table; `data/ochiq_tuman.xlsx` (openpyxl, 10 sheets, deterministic byte-identical regeneration); boundaries GeoJSON catalogued (CI-generated from pdlpad/SOATO CC BY contours, candidate not official, no local checksum); citation block + static-file API URL patterns + changelog summary in manifest/page; checker verifies manifest checksums/rows/sizes, codebook=registry, workbook sheets, workflow list; full accumulated workflow cp list 23 files in `docs/DATA_CENTRE.md`; browser/mobile QA pending |
| 12.1 | Research tools | Implemented locally 2026-12-23, stacked on 12.0, not merged/live — inside the data-centre section of index.html (no new page/nav, cleaner sector layout unchanged), all client-side from lazy-loaded deployed `data/SIAT_panel.csv` + dictionary/codebook/names for labels (raw fallback while pending deploy), no server and no new data files/workflow additions: descriptive statistics per indicator-year for the 54 panel indicators (n, missing, simple mean, weighted mean following 10.2 — wage employment-weighted, rates/shares/per-capita population-weighted, counts/totals none stated — median, sample SD, type-7 quartiles, named min/max, unit); correlation explorer (two indicators + year, Pearson r + Spearman ρ mid-ranks, pairwise n, scatter hover/click district identification, log10 both-axes positive-only with reduced n, ecological-correlation/nominal/boundary-break/outlier caveats in five languages; regional/national/environmental context deliberately excluded so regional values are never correlated as if district data, missing excluded never zero); panel export builder (ticked indicators × year range × region, long/wide CSV with `#` metadata header: source/licence, geography, missing rule, nominal note, definitions-pending, citation) + codebook subset CSV; district comparison export 2–4 districts extending the history explorer; five-language labels/numbers; checker recomputes worked examples (wage 2025: mean 3,977,616, employment-weighted 4,201,103, median 3,404,340, Parkent min / Uçquduq max; wage × retail pc 2025 r=0.679 ρ=0.423 n=206, log r=0.633; doctors × beds r=0.831 ρ=0.587, log n=205); `docs/RESEARCH_TOOLS.md`; browser/mobile QA pending |
| 13.0 | UI and UX redesign | Polish implemented locally 2026-12-23, stacked on 12.1, not merged/live; sector taxonomy proposal pending Sobir decision — layout/sector row unchanged (proposal-first rule, checker guards the six current panels): typography scale + line-height 1.55, tabular numerals, centred headings audited (panel titles mirroring tabs kept for print/screen readers), global `:focus-visible` outline, ≥44px touch targets (sector buttons were ~37px), table header shading/hover/wrap, badges semibold, muted text `#536779`→`#47586a`, WCAG contrast computed for all text pairs (all AA; orange graphical-only), mobile topbar wrap fix (390px search collapsed/language clipped before), reduced-motion, print stylesheet for district profile (header/pickers/sector bar/data centre hidden, all sector panels print), five-language freshness line on index/map/history (data as of 23 Dec 2026, panel 2010–2026, population 2026/most series 2025); `docs/UI_REDESIGN_PROPOSAL.md`: four taxonomy options with Chromium-measured label widths in five languages (A current ru 517px, B audit-6 773px, C short-6 630px, D audit+Overview 7 tabs 849px vs 1052px desktop), full block-by-block migration mapping, pros/cons, recommendation Option D with `?sector=` aliases, sub-decisions on regional rows and map-page filtering — taxonomy NOT implemented until Sobir chooses; browser/mobile QA pending |
| 13.1 | Language quality | Drafted locally 2026-12-23, stacked on 13.0, not merged/live; native review pending — formal definitions for all 129 indicators in five languages from registry fields only (`scripts/build_definitions.py`, idempotent; geography/unit/provenance/caveats, official series flag source methodology not yet reproduced, none invented), in registry/codebook/Excel/subset export and behind a Definition disclosure in the data-centre codebook (lazy-loaded, layout unchanged); 377 translation rows proofread (duplicate Indicator row removed, Definition row added, deployed/explorer fixes, byudjet standardisation across keys/embedded/registry/thematic, apostrophe U+2018/U+2019 and placeholder audits clean); `docs/GLOSSARY.md` + `docs/LANGUAGE_QA.md` uncertain list; checker enforces definitions/glossary/apostrophes/no-duplicate-keys; browser/mobile QA pending |
| 13.2 | Mobile optimization | Implemented locally 2026-12-23, stacked on 13.1, not merged/live; layout/sector taxonomy unchanged — systematic headless-Chromium audit (55 page/language/width combinations 320–768px + 28 sector/data-centre views, staged live GeoJSON/area, external tiles/CDN blocked) and CSS-only fixes: environmental stats tables fixed-layout + ≤480px card transform (Russian page overflow 52–61px at 320px eliminated), history.html full-width pickers (20px overflow eliminated), mobile topbar grid (brand/language/search/data-centre), language menu viewport clamp + 44px buttons, mahalla chips/standalone links/checkbox label rows ≥44px, data-centre sticky header/first column, chart axis text raised to ~11px effective, map controls two-column grid + ranking table fixed-layout, 16px form controls (iOS zoom guard), scroll-margin under sticky sector bar; overflow 0 across matrix after fixes, checker guards the 13.2 tokens; `docs/MOBILE_QA.md` method/bugs/weights/remaining (real-device Leaflet/Open-Meteo/iOS glance still Sobir's; GeoJSON ~4.1 MB performance item documented, boundary fidelity is Sobir's decision); browser/mobile QA pending live verification |
| 14.0 | Final quality assurance | Implemented locally 2026-12-23, stacked on 13.2, not merged/live; layout/sector taxonomy unchanged — comprehensive audit in `docs/QA_REPORT.md` (statistical recomputation/coverage/zero/nominal/leakage, geographical 206/14 + Namangan combined + density, headless-Chromium functional matrix: five languages, deep links, search scripts/former names, back/forward, CSV/PNG/research exports, manifest checksums, Excel, CDN/panel failure states, accessibility headings/labels/focus/contrast, performance weights/gzip); bugs fixed: 13 mixed-script homoglyphs in district names (+ checker guard), untranslated boundary note, nine build scripts wiping 13.1 definitions on regeneration (preservation added), three destructive regexes in build_projections/build_inequality/build_open_budget deleting later-phase functions on re-run (narrowed to next function; offline builders verified idempotent, network builders patched not re-run); remaining: real-device Leaflet/Open-Meteo/iOS glance, live verification after stack merge + workflow cp line, native review, Sobir decisions (taxonomy, composite weights, GeoJSON simplification) |
| 15.0 | Public release | Release package prepared locally 2026-12-23, stacked on 14.0, not merged/live, nothing announced — README rewrite, `CHANGELOG.md`, `docs/MAINTENANCE.md`, `docs/RELEASE_CHECKLIST.md` (merge/workflow/live steps, pending decisions, announcement drafts uz/ru/en/kaa), `CITATION.cff`, `version.json` 1.0.0-rc.1, meta/OG tags on all pages, `sitemap.xml`, `robots.txt`, `og-image.svg` (workflow copy-line addition documented); checker extended |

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

### 2026-12-26 — Ochiq Tuman 2.0 Phases 0–3 (v1.2.3)

Baseline: main `169b03b` (PR #44), live v1.2.2. Pre-existing checker
failures recorded, not absorbed: xlsx manifest size/sha256 stale,
workbook codebook rows != registry (data rebuild, own approval).
Phase 1 fixed artificial 2026 wage/unemployment chart points in the
analytical territory report (exact-year historical observations, no
carry-forward; latest-available summaries labelled with actual year;
coverage counts). Phase 2: indicator-matched aggregation weights
(wage by employed, unemployment by labour force). Phase 3: national
self-comparison (=100) removed. Docs: `docs/IMPLEMENTATION_ROADMAP.md`,
`docs/STATISTICAL_AUDIT.md`, `docs/KNOWN_LIMITATIONS.md`. Tests:
`scripts/test_analytical_observations.mjs` + checker guards.


### 2026-12-26 — Ochiq Tuman 2.0 Phases 4–7 (v1.4.1)
Phase 4 geography CSVs + comparable panel 192/206, history Modes A/B/C with break markers. Phase 5 registry fields all 135 (provisional where numerator/denominator unverified). Phase 6 primary navigation; Phase 7 awkward phrases fixed. Phase 12 report date already Intl long; Phase 13 DATA_DICTIONARY/METHODOLOGY/REPLICATION_GUIDE; Phase 14 revision log; Phase 15 baseline index 426,756 B (gzip 128,403), language 232,238 B; Phase 16 statistical tests. Next: integrate Phase 8–11 diagnostics/advanced/spatial, then ship/verify, Phase 17 adversarial review before any 2.0.0 claim.

Phase 8–9 diagnostics shipped in v1.4.1 PR #46 live verified build adddebf1608c. Phase 10–11 advanced/spatial in v1.7.1. Remaining: Phase 12 report polish, 13 exports (Parquet/Stata), 14 automation workflow (Sobir workflow edit), 15 architecture/perf real-browser, 16 full browser matrix, 17 adversarial review — do not claim 2.0.0 yet.
