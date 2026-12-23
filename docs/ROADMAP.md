# Ochiq Tuman — roadmap

Ochiq Tuman is a district-level data observatory for Uzbekistan: every district
and district-level city, comparable indicators with their sources, interactive
map, historical data and downloads. Live site:
https://sobirbe.github.io/ochiq-tuman/

Ambition, honestly qualified: **every publicly available district indicator,
with its source** — every indicator that is publicly available, legally
reusable and documented well enough to trust. Completeness means every dataset
at its honest geography, not every dataset squeezed to districts.

## Completed and implemented phases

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

"Implemented" means built but not yet through comprehensive browser and mobile
testing; "Verified"/"Completed" is used only after checks have actually run.

## Remaining phases (23 retained)

| Phase | Development area | Scope |
|---|---|---|
| 7.0 | Historical air pollution | Reuse Ochiq Mahalla PM2.5 data, 2015–2024 |
| 7.1 | Official environmental statistics | Collect district-level ecological indicators from SIAT |
| 7.2 | Satellite environmental indicators | Vegetation, land use, surface temperature and water resources |
| 7.3 | Environmental dashboard | Historical trends and environmental maps |
| 8.0 | Historical data expansion | Extend statistical coverage before 2010 wherever official data exists — done 2026-12-22: national context from 1991 published, district pre-2010 catalogued as gap (see `docs/HISTORICAL_INVENTORY.md`) |
| 8.1 | Administrative history | District formations, mergers, divisions and renaming — done 2026-12-22: 20 events with labelled confidence, timeline + break markers + former-name search aliases (see `docs/ADMIN_HISTORY.md`) |
| 8.2 | Additional economic indicators | Industry, agriculture, investment, construction and district-level output where available — done 2026-12-22: SIAT section 1 inventoried (1,772 leaves, 507 annual geography-verified: 114 district, 127 regional, 143 national, 123 other); 12 district series published (industry, investment, construction, housing commissioned, market services, exports/imports, small business), regional GRP/agriculture as context, district agriculture excluded as all-zero placeholder (see `docs/SIAT_ECON_INVENTORY.md`) |
| 8.3 | Social infrastructure | Education, healthcare, utilities and public services — done locally 2026-12-23 (stacked branch, not merged/live; approval card timed out overnight): SIAT section 2 Social sphere + Living standards inventoried (873 annual geography-verified: 43 district, 220 regional, 602 national, 8 other); 25 district series published (derived pupils total, hospitals/doctors/beds, vaccination, disease incidence, housing stock incl. the 11 Phase 7.1 series, commissioned facilities/networks), 12 regional context series (preschool/schools/teachers are regional-only in SIAT); placeholder all-zero years dropped whole (see `docs/SIAT_SOCIAL_INVENTORY.md`) |
| 9.0 | Public finance | District budgets, expenditure and revenue — done locally 2026-12-23 (stacked on 8.3, not merged/live): no admitted district budget series in structured open sources (SIAT no finance section; OpenBudget 403/no API; kengash decisions are plans/documents); regional local-budget execution 2018+2023 (MEF) + derived coverage/transfer share/per-capita in Region sector, national central-budget education/health expenditure 2016–2025 (SIAT 4774/4771) in Overview, execution vs plans kept distinct (see `docs/PUBLIC_FINANCE_INVENTORY.md`) |
| 9.1 | Open Budget integration | Participatory budgeting and winning projects — done locally 2026-12-23 (stacked on 9.0, not merged/live): portal blocks automated access (403/no documented API, nothing scraped); national season aggregates 2023-1..2025-2 + regional allocated funds 2026-1 published from CC BY compilation of portal statistics (secondary flag, proposals/winners/allocations distinct, winning value ≠ execution, votes by season unpublished); district/mahalla projects documented gap with draft MEF request (see `docs/OPEN_BUDGET_INVENTORY.md`) |
| 10.0 | Demographic projections | Population forecasts with transparent assumptions — done locally 2026-12-23 (stacked on 9.1, not merged/live): trend projection base 2026 to 2035, district growth 2016–2026 (post-break windows via crosswalk) shrunk 0.5/0.3/0.2 toward regional/national, low/high ±0.5pp, dashed+banded and labelled not observed; backtest 2021→2026 MAPE 1.67%, band coverage 83.7%; not cohort-component (no district age–sex data); national total vs UN WPP 2024 stated (see `docs/PROJECTIONS.md`) |
| 10.1 | Regional inequality analysis | Disparities, concentration and convergence — done locally 2026-12-23 (stacked on 10.0, not merged/live): 13 district indicators, per year national + within-region population-weighted/unweighted Gini and CV, p90/p10, named max/min, top-decile share, Theil between/within-region decomposition, sigma and beta convergence (break districts excluded + sensitivity); Region-sector table (selected district's region vs country) + wage-Gini trend; district inequality ≠ household inequality stated in five languages (see `docs/INEQUALITY.md`) |
| 10.2 | District benchmarking | Compare districts with regional and national averages — done locally 2026-12-23 (stacked on 10.1, not merged/live): every profile indicator carries rank (1 = highest, observed only), percentile, region/national averages (population-weighted rates/shares/per-capita, employment-weighted wage, simple means for counts/totals, simple means published alongside), index national = 100 and peer-group median (cities 31 / Tashkent districts 12 / large 67 / medium 61 / small 35 by 2026 population); higher-worse flagged in five languages; `data/benchmarking.csv` 11,101 latest-year records, checker-recomputed (see `docs/BENCHMARKING.md`) |
| 10.3 | Composite development indicators | Transparent multidimensional development indices — done locally 2026-12-23 (stacked on 10.2, not merged/live): 18 published district components in 4 domains (economy & work, health, housing & utilities, environment; 2025, PM2.5 2024, vegetation 2025), mid-rank percentile normalisation, equal domain weights **provisional pending Sobir's decision**, domain ≥half components and composite ≥3 domains + ≥14/18 components, no imputation (Namangan pair scored on 3 domains, environment missing); sensitivity equal-indicator/economy-heavy/environment-heavy/leave-one-domain-out with Spearman ρ and per-district rank range; relative position not welfare, components shown alongside, never replacing underlying indicators (see `docs/COMPOSITE.md`) |
| 11.0 | Advanced thematic maps | Interactive choropleth maps for statistical indicators — done locally 2026-12-23 (stacked on 10.3, not merged/live): 114-indicator catalogue grouped by theme (54 panel district series lazy-loaded from deployed panel CSV, 19 environmental, 35 regional/national context, composite score+domains, central projection labelled not observed; 14 meta-indicators excluded documented), honest geography unchanged, classification quantile/equal-interval/Jenks/std-dev/diverging with fixed-breaks-across-years default, colourblind-safe toggle, year slider+animation, PNG/CSV export with source attribution, Tashkent city inset (cartogram deferred, documented), URL state (see `docs/THEMATIC_MAPS.md`) |
| 11.1 | Ochiq Mahalla integration | Navigate between district and mahalla profiles — done locally 2026-12-23 (stacked on 11.0, not merged/live): district profile lists its mahallas (9,471 in 205 groups, Namangan combined 168 never split) with search, each name deep-linking to its Ochiq Mahalla passport (link pattern verified live against the site sitemap; retired /mahalla index and /tuman pages not linked), modelled PM2.5 2024 and vegetation 2025 within-district ranges, boundaries pre-2025-mergers stated in five languages; full index lazy-fetched (`data/mahalla_index.json/.csv`), summary embedded; reverse-link specification for ochiq-mahalla in `docs/MAHALLA_INTEGRATION.md` |
| 12.0 | Research data centre | CSV, Excel, GeoJSON, codebooks and source documentation — done locally 2026-12-23 (stacked on 11.1, not merged/live): data-centre section in index.html (top-row link, sector layout unchanged, catalogue lazy-loaded) over `data/data_manifest.json` (24 datasets, five-language names, geography/years/rows, per-file format/size/sha256/updated, source+licence, deployed vs pending-deploy marked, SIAT_long excluded documented), `data/codebook.csv/.json` for all 129 indicators (definitions pending Phase 13.1, flagged), `data/ochiq_tuman.xlsx` workbook (README/codebook/panel/dictionary/context/composite, byte-identical regeneration), GeoJSON boundaries catalogued with provenance (CI-generated candidate boundaries, CC BY, not official), citation block + static-file API patterns; full accumulated workflow cp list (23 files, Phases 8.2–12.0) in `docs/DATA_CENTRE.md` |
| 12.1 | Research tools | Descriptive statistics, correlations and panel-data exports — done locally 2026-12-23 (stacked on 12.0, not merged/live): tools inside the data-centre section of index.html (no new page/nav, sector layout unchanged), computed client-side from the deployed panel CSV (54 panel indicators only; regional/national/environmental context deliberately excluded from correlation to avoid fake district precision, missing excluded never zero): descriptive statistics per indicator-year (n/missing, simple + weighted mean — wage employment-weighted, rates/shares/per-capita population-weighted, counts none — median, sample SD, quartiles, named min/max), correlation explorer (Pearson + Spearman mid-ranks, pairwise n, scatter with click-to-identify, log10 toggle positive-only, ecological/nominal/break/outlier caveats in five languages), panel export builder (indicators × years × region, long/wide CSV with metadata header) + codebook subset CSV, district comparison export (2–4 districts); worked examples checker-recomputed (wage 2025 mean 3,977,616, employment-weighted 4,201,103; wage × retail pc r=0.679, ρ=0.423); no new data files or workflow additions (see `docs/RESEARCH_TOOLS.md`) |
| 13.0 | UI and UX redesign | Simplify navigation, typography and district profiles — polish done locally 2026-12-23 (stacked on 12.1, not merged/live), taxonomy proposal pending Sobir: within current layout only (sector row unchanged, proposal-first rule) — typography/line-height scale, tabular numerals, global focus-visible outlines, ≥44px touch targets, shaded table headers/row hover, muted text darkened (contrast table in proposal doc, all text AA), mobile topbar wrap fix (search/language were clipped at 390px), reduced-motion support, print stylesheet (all sector panels print, nav/data-centre hidden), five-language freshness line (data as of 23 Dec 2026, panel 2010–2026); `docs/UI_REDESIGN_PROPOSAL.md` measures four sector-taxonomy options in five languages (current worst ru 517px; audit-6 773px; short-6 630px; audit+Overview 7 tabs 849px — all fit 1052px desktop one line), maps every current block to proposed tabs, recommends Option D (Overview · People · Economy & work · Housing & services · Environment · Budget · Region) with old `?sector=` aliases — **approved by Sobir and implemented 2026-12-23** together with a calm first-visit landing (search, national map, three entry tasks; deep links/returning visitors straight to profile), map-page tabs filtering the whole catalogue, checker guards updated |
| 13.1 | Language quality | Professional proofreading of all five languages — drafted locally 2026-12-23 (stacked on 13.0, not merged/live), native review pending: formal definitions for all 129 indicators in five languages generated from registry fields only (`scripts/build_definitions.py`; honest geography, unit, official/derived/modelled/secondary/projection provenance, nominal/allocated/season/composite/inequality caveats; official series flag that the source methodological definition is not yet reproduced — none invented), stored in registry + codebook CSV/JSON + Excel + subset export, shown behind a Definition disclosure in the data-centre codebook (lazy-loaded); proofread of all 377 translation rows (duplicate row removed, Definition row added, deployed/explorer mistranslations fixed, Uzbek byudjet spelling standardised incl. keys/embedded/registry, apostrophe and placeholder audits clean, checker-enforced); `docs/GLOSSARY.md` terminology standard + `docs/LANGUAGE_QA.md` uncertain-strings list for native review, Karakalpak first; Karakalpak district names still 0/206 |
| 13.2 | Mobile optimization | Responsive maps, charts and smartphone navigation — done locally 2026-12-23 (stacked on 13.1, not merged/live), layout/sector taxonomy unchanged: headless-Chromium matrix (index × 5 languages × 320/360/390/430/768px; map/history × ru/kaa/en; all sectors + data centre at 320/390 ru/kaa) found and fixed Russian environmental-table page overflow (52px at 320px Land/Heat & water/Housing, 61px Region), history.html 20px overflow at 320px, four-row mobile topbar + language menu extending off-screen, sub-44px tap targets (mahalla chips, standalone links, checkboxes), data-centre tables without sticky orientation, chart axis text ~5px effective, ragged map controls; fixes are CSS-only per page + language-menu clamp, checker-guarded; overflow 0 across the matrix after fixes; `docs/MOBILE_QA.md` has method, bugs, weights (+4.8 KB total) and remaining real-device/Leaflet/iOS checks for Sobir |
| 14.0 | Final quality assurance | Statistical, geographical, accessibility and performance testing — done locally 2026-12-23 (stacked on 13.2, not merged/live), layout unchanged: independent recomputation + headless-Chromium functional matrix (five languages, deep links, multi-script/former-name search, back/forward, map/research exports, CDN- and panel-failure error states) in `docs/QA_REPORT.md`; bugs fixed — 13 mixed-script homoglyphs in district names (Latin A/p in Cyrillic, Cyrillic а in English; checker now rejects), untranslated boundary note (separator defeated text-node matching), nine build scripts wiping Phase 13.1 definitions on regeneration (now preserved), three destructive draw-function regexes deleting later phases' code on re-run (narrowed; offline builders verified idempotent); coverage/zeros/nominal/regional-leakage audits clean, manifest checksums match, accessibility pass with notes, performance table in report (GeoJSON ~1.3 MB gzip dominates slow-3G); real-device/live verification still pending Sobir |
| 15.0 | Public release | Documentation, attribution and long-term maintenance — release package prepared locally 2026-12-23 (stacked on 14.0, not merged/live, nothing announced): README rewritten (honest-geography principles, source/licence table, citation, build order, gaps, corrections placeholder), `CHANGELOG.md` (7.0–15.0), `docs/MAINTENANCE.md` (update calendar, SIAT refresh, versioning, deploy/rollback), `docs/RELEASE_CHECKLIST.md` (merge stack, workflow paste, live verification, pending decisions, announcement drafts uz/ru/en/kaa — drafts only), `CITATION.cff` (project-name author pending Sobir), `version.json` 1.0.0-rc.1, meta/OG tags, `sitemap.xml`/`robots.txt`/`og-image.svg` (root files need the workflow copy-line addition). Public release itself — merge, deploy, live verification, announcement — awaits Sobir |

## Guardrails (apply in every phase)

- **Indicator registry first.** Every indicator is one record in
  `data/indicator_registry.json`: theme, tier (core / extended / context /
  document), spatial-support class, unit, polarity, source and licence,
  coverage, update path, five-language labels. Pages, maps, rankings,
  downloads and the codebook are generated from the registry.
- **Spatial support: never fake district precision.** Classes:
  `district_measured`, `district_aggregated_grid`, `point_station`,
  `regional_context`, `national_context`. District choropleths and rankings
  only for the first two; regional/national figures appear in a labelled
  context panel, never copied identically into every district. The test is
  interpretability, not computability.
- **Comparability discipline.** Every figure carries year, unit, source,
  coverage and quality flag. Modelled and official values are never mixed in
  one series. Missing stays missing, never zero. Regional GRP is never
  substituted for district GRP.
- **Documented gaps.** Indicators not published at district level, or not
  legally reusable, go to `docs/GAPS.md` and show "not published" in the UI.
- **Admission test.** New indicators need district granularity (or an honest
  spatial-support class), identifiable source and licence, definition and
  unit, stated coverage, an update path, and five-language labels or a marked
  translation gap.
- **Cross-cutting quality.** Five-language completeness and browser/mobile QA
  run in every phase as it ships; Phases 13–14 are the final polish pass, not
  the first check.
- **History needs the crosswalk.** Pre-2010 series (8.0) carry the
  administrative-history crosswalk (8.1) so boundary changes are not read as
  real change.
- **Projections and composites publish their methods.** Assumptions, base
  year and uncertainty for projections (10.0), visually distinct from observed
  data; components, weights, normalisation and sensitivity for composite
  indices (10.3), never replacing the underlying indicators.
- **Benchmarks computed honestly.** Regional/national averages are
  population-weighted for rates, with the method stated (10.2).
- **Finance distinctions kept.** Budget execution, allocations and Open Budget
  project status stay distinct (9.0–9.1).
- **A merged PR is not live until the deploy succeeds** and the change is
  verified on the live site.

## District selection and profile presentation spec

District selection must work three ways:

1. **Type-to-search** by district name in all scripts/languages (Uzbek Latin,
   Uzbek Cyrillic, Karakalpak Latin, Karakalpak Cyrillic, Russian, English)
   or by SOATO code, with apostrophe/diacritic/case normalisation.
2. **Region, then district**: choose a region (viloyat / Karakalpakstan /
   Tashkent city), then a district within it.
3. **Click on the national map.**

On selection, the profile shows a **regional locator map**: the selected
district highlighted (filled) among the other districts of its region
(siblings muted, region outline shown), with a small national inset showing
where the region sits in Uzbekistan.

Below the map, the headline variables: population, territory/area,
population density, PM2.5 and temperature — each with year/period, source and
spatial-support label:

- Population, area, density: district figures with year and source; density
  is derived (population ÷ area) and labelled approximate where boundaries
  are approximate.
- PM2.5 and temperature: current modelled values (Open-Meteo) with timestamp,
  labelled modelled, never presented as station measurements or annual means.
- GRP per capita is **not** a headline variable and has no profile card:
  district GRP is not published, and the regional figure is unnecessary on
  the district profile. It remains only as a gaps-register entry
  (`docs/GAPS.md`).

Status: implemented. Type-to-search accepts Uzbek Latin, Uzbek Cyrillic,
Russian and English names plus SOATO code (official SIAT classifier names in
`data/district_names.json`; Karakalpak names remain a documented gap),
region-then-district selection uses verified SOATO-prefix region membership
(14 regions, counts sum to 206), and the profile shows the regional locator
map with national inset and clickable sibling districts above the headline
variables. The GRP headline card was removed in the foundations slice.
Browser/mobile verification remains part of Phase 14.0 QA.
