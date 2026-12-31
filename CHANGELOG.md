# Changelog — Ochiq Tuman

All notable changes by development phase. Dates are Asia/Samarkand.
All phases below are merged and verified live at
https://sobirbe.github.io/ochiq-tuman/ as of 1.0.0 (2026-12-23).
Entries marked "local" record how they were built overnight on
2026-12-22/23 before shipping in PR #14.

## Unreleased

- Education and Health are separate profile tabs and report choices, using the same indicators as before.
- Karakalpak names for all regions and Tashkent city, from the Karakalpak pages of gov.uz. District names outside Karakalpakstan are still in Uzbek.
- District profiles block for about half as long while loading.
- Profile headline figures appear much sooner and pages move less while loading (`docs/PERFORMANCE.md`).
- Each district map is one Tab stop; arrow keys, Home and End move between areas.
- Profile shows district or city, data update date, the source and status of each headline figure, year-on-year changes (not across known breaks) and a population data table with CSV.
- Report settings: choose contents and themes, and add a comparison appendix with another district and regional or national medians.
- Arrow keys move between section tabs, Escape closes the language menu, focused map areas are outlined, and more screen-reader labels are translated.
- Earlier composite method and its results kept: `docs/COMPOSITE_HISTORY.md`.
- Karakalpak names for the Republic of Karakalpakstan and its 16 districts and Nukus city, from the Karakalpak page of the Joqarǵı Keńes (retrieved 2026-12-31). Names elsewhere in the country are still shown in Uzbek.
- Translation is applied only to the parts of a page that change, not the whole page each time. Fixes map tooltips losing their composite-index text.
- Profile shows the SOATO code and a copy-link button.
- Less layout movement while pages load; profile and map tabs now have a tab-list parent for screen readers. Measured results in `docs/PERFORMANCE.md`.
- Data centre: long-format district panel (`data/SIAT_panel_long.csv.gz`, one row per district, indicator and year, with source and comparability notes).
- Deploy now fails if a catalogued file is missing from the site; sensitivity result files added to the deployment.
- Comparison: up to five districts in a shareable link, region filter, values / % change / index / percentile views, district-median benchmarks, latest common year and series-break warnings.
- Homepage footer and compare action; search tolerates omitted apostrophes; remaining untranslated labels on profiles fixed.
- The bare site address opens the national page; returning visitors get a "Continue with …" link.
- Composite block shows the equal-weight rank beside the scenario range, with indicator and domain coverage; component count corrected to 17.
- Added weighting-scenario diagnostics (`data/composite_sensitivity.csv`) and a health-domain sensitivity test (`docs/HEALTH_DOMAIN_SENSITIVITY.md`). Published scores and ranks are unchanged.
- Added a baseline regression check (`scripts/check_baseline.py`) to the deploy workflow.
- Map page: removed the Tashkent city inset that covered part of the map (PNG export keeps it).

- Units in profile Highlights; SIAT last-updated date for 19 indicators.
- Map shows a loading message until boundaries are drawn.
- Tied ranks shown as ranges.
- README version corrected to 1.7.1.
- `docs/HEALTH_SCORE_REVIEW.md` added.
- Warnings for the 2018 unemployment method change and the 2025 jump in doctors; SIAT dates now use each dataset file's last-modified date.
- Measles vaccination removed from the composite health score (17 components; tied for half of districts). Scores and ranks changed; the indicator stays on profiles.

## 1.7.1 — 2026-12-26

Phases 10–11 advanced and spatial analysis module + weights.

## 1.4.1 — 2026-12-26

Phases 4–7: geography tables/modes, registry methodology fields, primary navigation, language fixes. Diagnostics/advanced analysis follow in next increment.

## 1.2.3 — 2026-12-26

Ochiq Tuman 2.0 Phases 0–3. Phase 0: baseline recorded (main
`169b03b`, live v1.2.2; pre-existing checker failures — xlsx manifest
stale, workbook codebook rows != registry — documented, not absorbed)
with `docs/IMPLEMENTATION_ROADMAP.md`, `docs/STATISTICAL_AUDIT.md` and
`docs/KNOWN_LIMITATIONS.md`. Phase 1 (critical): the analytical
territory report no longer plots artificial 2026 wage/unemployment
points — historical charts use exact-year observations only, nothing
is carried forward; summary figures use the latest available
observation labelled with its actual year; observation helpers
(`getExactObservation`, `getLatestAvailableObservation`,
`getCommonObservationYear`, `getHistoricalSeries`,
`getObservationCoverage`, `getComparableObservations`) return
coverage counts, shown in report tables. Regression tests in
`scripts/test_analytical_observations.mjs`, guards in the checker.
Phase 2: aggregation weights match the indicator — wage by employed,
unemployment by labour force derived in the observation year,
population ratios by population; no universal population weighting.
Phase 3: national reports no longer compare the country with itself
(no National = 100 column/chart/KPI, no duplicate domain marks).
Five languages, Uzbek Latin ZRU-1184 (Ö/Ğ/Ş/Ç), citations unchanged
(full references in Data centre, short source + year in place).

## 1.2.2 — 2026-12-26

Full citations, references and licences now live in one place: the
Data centre "Sources and licences" section
(`?sector=datacentre#sources`) — how to cite Ochiq Tuman, SIAT/stat.uz,
IMRS/HSE Atlas (2026) with page numbers, CAREC (2022), Ministry of
Economy and Finance / Open Budget, ACAG PM2.5 and Ochiq Mahalla
satellite layers, OpenStreetMap/HDX/pdlpad boundaries, Open-Meteo,
UN WPP 2024, and the licence summary with carve-outs. District
profile, static district pages and district/region/analytical reports
no longer repeat the full citation block: each figure keeps its short
source and year/period (evidence-table source column, table source
column, IMRS short source with page), denominators and caveats stay in
place, licence-required short attribution stays (© OpenStreetMap
contributors, ODbL), and a discreet "Sources and licences" link leads
to the full section. Downloads keep their embedded attribution
unchanged. Five languages, Uzbek Latin in ZRU-1184 spelling
(Ö/Ğ/Ş/Ç), Karakalpak translated with district-name fallback as
before. Checker guards: no full citation blocks on district/static/
report surfaces, sources anchor and full references present in the
Data centre, short source present on static pages and in reports.

## 1.2.1 — 2026-12-25

Neighbour interactivity across the three locator surfaces. Profile:
every locator polygon (nation box, region box, enlarged district panel)
now shows a tooltip with the district name, latest population with its
year and composite score/rank (2025) — the same facts in its `<title>`
and `aria-label`, in all five languages (Uzbek Latin in ZRU-1184
spelling); hover/focus lifts the polygon and scales its neighbour
label; other-region context polygons in the region box are clickable
and keyboard-focusable instead of inert; a tap/click or Enter/Space
opens that district, with focus restored after keyboard switching.
Reports: cloned locator neighbours stay live through delegated
click/Enter handling and switch the district while keeping the same
report kind, level, sector, year and language; hover lift is
screen-only and print output is unchanged. Static district pages:
sibling polygons are links to the same-language static page of that
district, with the same rich title/aria-label and hover/focus lift in
all five languages. Checker guards cover all three surfaces. The
approved locator layout is unchanged.

## 1.2.0 — 2026-12-25

Analytical report builder (approved Qumqörğon sample generalised to all
206 districts): socio-economic analytical report for the chosen district,
with region/national variants reusing the Territory/Report-year
selectors, deep link `?soato=<code>&report=analytical`, client-side
print/PDF. Core argument bullets first (overall / strengths / pressures /
priorities, each with evidence numbers), then detailed analysis —
people, economy & work, housing & services, health, budget context
(regional only, no district budget invented), composite/peers/region
position with real-boundary locator and region choropleth, trends &
watchlist, evidence-based priorities, methods and evidence table.
Environment is headline PM2.5 + summer land-surface temperature only,
crosslinked to Ochiq EcoAtlas; no ecological analysis section (checker
guard). Five languages (Uzbek Latin ÖĞŞÇ, Uzbek Cyrillic, Karakalpak
with Uzbek Latin district-name fallback, Russian, English). Narrative
guardrails: missing never zero, nominal labelled current prices,
regional values labelled context, composite caveats and sensitivity,
sharp jumps flagged not interpreted. See `docs/ANALYTICAL_REPORT.md`.

## 1.1.0 — 2026-12-25

Uzbek Latin orthography, law ZRU-1184 (21 Oct 2026, effective
22 Apr 2027), applied ahead of the effective date: O‘→Ö, G‘→Ğ,
Sh→Ş, Ch→Ç; `ng` no longer a letter, spelling unchanged; tutuq
belgisi remains as ʼ (`maʼlumot`). Every Uzbek Latin display surface
converted — UI strings (541 translation rows), district/region names
(116 of 206 districts, 5 of 14 regions respelled; Özbekiston, Toşkent,
Çilonzor, Ğuzor), mahalla names, static district pages, reports, map
labels, download labels and codebook Uzbek columns, generator scripts
and user-facing Uzbek in docs. The site name displays as Oçiq Tuman in
Uzbek Latin. Karakalpak, Russian, English and Uzbek Cyrillic are
unchanged; URLs, slugs, SOATO codes and identifiers are unchanged.
Search folds old and new spellings together (O'zbek/Özbek,
Toshkent/Toşkent, Chilonzor/Çilonzor, G'uzor/Ğuzor) in district,
mahalla, dataset and codebook search; pre-2027 name forms are kept as
search aliases in `data/district_names.json`. Checker guards in
`scripts/check_site.py` (rules in `scripts/uz_latn.py`, exceptions in
`docs/LANGUAGE_QA.md`) fail on old-orthography Uzbek Latin strings
outside the documented exception list.

## 1.0.6 — 2026-12-25

Reproducibility and documentation honesty (critical review
batch 4): `docs/REPRODUCIBILITY.md` states the full pipeline order
and what cannot be rebuilt from this repo alone (PM2.5 weights,
satellite aggregation upstream, internal SIAT_long coverage,
binary workbook/og PNG pending CI lines); `requirements.txt` pins
build dependencies. Percentile documentation now gives the exact
implemented formula `100 × (below + 0.5 × (ties − 1)) / (n − 1)`
in benchmarking and composite docs (was described as the simple
share below). Stale counts fixed in GAPS/QA/LANGUAGE_QA/
RELEASE_CHECKLIST (135 indicators, 538 translation rows, weights
confirmed not provisional). Checker guards added for all of the
above plus the batch 1–3 fixes.

## 1.0.5 — 2026-12-25

UX/SEO/accessibility (critical review batch 3): `lang=uz-Cyrl`
(and uzc/uz-Latn) aliases accepted, so Uzbek-Cyrillic readers keep
their language crossing from Ochiq EcoAtlas; landing and locator
map districts are keyboard-focusable buttons (Enter/Space, visible
focus); og:image is now a 1200×630 PNG (`scripts/build_og_image.py`,
CI staging line pending in `docs/DATA_CENTRE.md`) instead of an SVG
social platforms do not render; sitemap lists all 1,030 static
district variants with a fresh lastmod (`scripts/build_sitemap.py`);
data-centre intro/status chrome translated in five languages;
sector headings no longer duplicate the tab labels visually
(screen-reader only).

## 1.0.4 — 2026-12-25

Licence and staging honesty (critical review batch 2):
`LICENSE-DATA.md` now lists explicit carve-outs — SIAT and
IMRS/CAREC underlying values are attribution-only, not CC BY, and
the compilation licence does not relicense them; static-page
citations, README, CITATION.cff and version.json say the same.
Method citations in the UI now point to the repository
(github.com/Sobirbe/ochiq-tuman/blob/main/docs/…) instead of
unstaged `docs/…` paths that 404ed on the site. The manifest no
longer lists the unpublished internal `SIAT_long.csv` as an
excluded download, IMRS files are marked deployed (live since
a9bb17b), and the local Pages workflow copy list is reconciled
with the live deploy in `docs/DATA_CENTRE.md`.

## 1.0.3 — 2026-12-25

Data corrections from the 2026-12-25 critical review
(`docs/DATA_CORRECTIONS.md`): Chilonzor/Yangihayot dwellings code
swap fixed (2010–2018 apartment dwellings back on Çilonzor);
293 pre-formation / placeholder-zero housing-amenity rows removed
(gas 139, sewage 53, hot water 62, heating 39; Tomdi/Norin gas
zeros kept as possibly genuine); Asaka investment totals (0,
2011–2025) and the inconsistent 2016 investment per-capita series
nulled with the identity documented; IMRS urban-share caveat
corrected to 50.1% (45.6% excluding Tashkent city) in five
languages; six IMRS/HSE Atlas series registered (registry 135:
75 district-measured + 6 grid-aggregated + 34 regional + 18
national + 2 point) and headline count claims made honest;
Namangan combined PM2.5 labelled on static pages and in reports.
Composite, benchmarking, thematic maps, environment dashboard and
inequality rebuilt from the corrected series.

## 1.0.2 — 2026-12-25

IMRS/HSE Atlas (2026) context panels (pp. 28, 52–54), five languages:
preliminary 2026 census (over 39 million) and the IMRS forecast
(50 million by 2050) in the People tab beside this site's own
projection (2026 base 39.02m; 2030 42.13m; 2035 46.38m) — compared,
not replaced, with the difference explained and no invented regional
forecast numbers; expected average annual flood deaths/losses/
affected for all 14 regions in the Environment tab (Country Risk
Profile: Uzbekistan, CAREC 2022, via Atlas p. 28; totals 219 deaths
and $398.6m a year, Karakalpakstan 32 / $65.2m / 32,224), labelled
regional context and never used to rank districts; urban population
share by region in the Region tab as printed on p. 52 (Fergana 56.8%
… Khorezm 33.0%), with the Atlas's internal inconsistency stated
(regional shares imply 50.1% nationally — corrected in 1.0.3 from
an earlier ≈45% that excluded Tashkent city — vs 54.5% in the
p. 53 text).
Data `data/imrs_context.json`/`.csv` (pending-deploy in the manifest;
embedded in `index.html` meanwhile), method and caveats in
`docs/IMRS_CONTEXT.md`.

## 1.0.1 — 2026-12-25

IMRS/HSE Atlas (2026) climate adaptation rating: the p. 74 top-25%
table (22 units, five risks × SSP1-2.6/SSP2-4.5/SSP5-8.5, ranks
transcribed as printed, not recomputed) in the Environment tab at
`?sector=environment#imrs-rating`, with a profile badge for districts
in the table (Tashkent labelled city-wide on all 12 city-district
profiles) and prominent caveats: 195-unit Atlas universe vs 206
districts here, only the top table published, absence ≠ low risk,
vulnerability largely socio-economic. Hazard-only maps linked on
Ochiq EcoAtlas plate IX. Data `data/imrs_rating.json`/`.csv`
(pending-deploy in the manifest; embedded in `index.html` meanwhile),
method and caveats in `docs/IMRS_RATING.md`, five languages.

## 1.0.0 — 2026-12-23 (quiet release)

All 23 roadmap phases live and verified (PRs #1–#24). 206 districts in
14 regions, 129 registered indicators, five languages (Uzbek Latin,
Uzbek Cyrillic, Karakalpak, Russian, English), research data centre with
codebook and downloads, thematic maps, honest-geography labelling.

Decisions confirmed for 1.0.0: composite domains carry equal 25%
weights (provisional flags removed); data compilation CC BY 4.0, code
MIT, boundary GeoJSON ODbL, citation author "Ochiq Tuman project",
corrections via GitHub issues; data-centre pending-deploy marks cleared
(all catalogue files deploy under `/data/`).

Known limitations: Karakalpak translation native review pending and
Karakalpak district names not yet sourced (interface falls back to Uzbek
Latin names, never invented); boundaries are candidate research
geometry, not official; district budgets remain a documented gap (no
district revenue/expenditure series passes admission — regional/national
finance context only). No announcement made.

## 1.0.0-rc.1 (prepared locally 2026-12-23, superseded by 1.0.0 above)

### Phase 15.0 — Public release preparation (local)
- README rewritten: honest-geography principles, source/attribution/licence
  table, citation, build-script order, QA, gaps, corrections channel
  placeholder for the maintainer.
- This changelog (7.0–15.0), `docs/MAINTENANCE.md` (update calendar, SIAT
  refresh, annual tasks, versioning, deploy/rollback),
  `docs/RELEASE_CHECKLIST.md` (merge stack, workflow paste, live
  verification, pending decisions, announcement drafts in Uzbek, Russian,
  English and Karakalpak — drafts only, not published).
- `CITATION.cff` (project-name author pending maintainer decision),
  `version.json` (`1.0.0-rc.1`), meta description / Open Graph / Twitter /
  canonical / theme-color tags on all three pages, `sitemap.xml`,
  `robots.txt`, `og-image.svg` (deployment of the new root files needs the
  workflow copy-line addition documented in the checklist).
- Roadmap/progress statuses made honest for 8.3–15.0 (implemented locally,
  pending merge/live).

### Phase 14.0 — Final quality assurance (local)
- Full audit in `docs/QA_REPORT.md`: statistical recomputation, coverage,
  placeholder-zero and regional-leakage scans; geographical checks
  (206/14, SOATO, names, Namangan combined, density); functional headless
  tests (deep links, multi-script search, back/forward, exports, CDN /
  Open-Meteo / panel-404 error states); accessibility; performance;
  five-language render matrix.
- Fixed: 13 mixed-script homoglyphs in district names (checker now rejects
  them), an untranslated boundary note, nine build scripts wiping Phase
  13.1 definitions on regeneration, and destructive regexes in three
  builders that deleted later phases' code on re-run. Offline builders
  verified idempotent.

### Phase 13.2 — Mobile optimization (local)
- 83-combination headless matrix (pages × languages × 320–768px): page
  horizontal overflow 0 everywhere after fixes. Russian sector tables,
  history pickers, topbar wrapping, 44px tap targets, chart axis text,
  sticky data-centre table columns, iOS zoom guard. Evidence:
  `docs/MOBILE_QA.md`. Boundary GeoJSON slow-connection cost documented;
  simplification is a maintainer decision.

### Phase 13.1 — Language quality (local, native review pending)
- Formal definitions for all 129 indicators in five languages (645 texts),
  generated from registry fields only; official series state that the source
  methodological definition is not yet reproduced. Status flagged
  native-review-pending, Karakalpak first.
- Proofread of 377 translation rows and 129 labels: duplicate row removed,
  mistranslations fixed, Uzbek budget spelling standardised to *byudjet*
  in code, registry and build scripts. `docs/GLOSSARY.md` (38 concepts × 5
  languages), `docs/LANGUAGE_QA.md` uncertain-strings list. Karakalpak
  district names remain 0/206, never invented.

### Phase 13.0 — UI/UX polish + taxonomy proposal (local)
- Within the existing layout only: typography, focus states, 44px touch
  targets, mobile topbar fix, table styling, WCAG AA contrast, print
  stylesheet (all sectors print), five-language freshness line.
- Sector-taxonomy redesign **proposed, not implemented**
  (`docs/UI_REDESIGN_PROPOSAL.md`): four options measured in five
  languages, all fit one desktop line; recommendation Option D
  (Overview · People · Economy & work · Housing & services · Environment ·
  Budget · Region). Maintainer decision pending.

### Phase 12.1 — Research tools (local)
- Client-side descriptive statistics, correlation explorer (Pearson/
  Spearman, scatter, log toggle, five-language caveats), panel export
  builder (long/wide CSV + codebook subset) and 2–4 district comparison
  export, inside the data centre. District panel indicators only —
  correlating regional/national context across districts would fake
  district precision.

### Phase 12.0 — Research data centre (local)
- Catalogue of 24 datasets (`data/data_manifest.json`: five-language names,
  geography, years, rows, formats, sizes, SHA-256, sources, licences),
  codebook for 129 indicators, Excel workbook (10 sheets, byte-identical
  regeneration), citation block, static-file API patterns. Internal
  `SIAT_long.csv` excluded with documented reason. Pending-deploy files
  marked and linked via raw GitHub until the workflow copy line is added.

### Phase 11.1 — Ochiq Mahalla integration (local)
- District profile lists its mahallas (9,471 in 205 groups, Namangan
  combined 168) with search, modelled PM2.5/vegetation ranges, and verified
  deep links to Ochiq Mahalla passports in the visitor's language.
  Reverse-link specification documented; that repository was not edited.

### Phase 11.0 — Advanced thematic maps (local)
- Map catalogue of 114 indicators in 11 theme groups (statistical,
  environmental, context, composite, projection badged not-observed);
  quantile/equal-interval/Jenks/std-dev/diverging classification, fixed
  breaks across years, colourblind-safe toggle, year animation, Tashkent
  inset, CSV/PNG export with attribution. Cartogram deferred with reasons.

### Phase 10.3 — Composite development indicators (local)
- 18 components, 4 domains, equal 25% domain weights **provisional pending
  maintainer decision**, percentile normalisation, no imputation, all 206
  scored, per-district sensitivity rank ranges (median width 46). Top:
  Urganç city, Çilonzor, Farğona city. Explicitly relative position,
  not welfare; components shown alongside.

### Phase 10.2 — District benchmarking (local)
- Every profile indicator carries rank among observed districts,
  percentile, region/national averages (population-weighted for
  rates/shares/per-capita, employment-weighted wage, simple mean for
  counts), index (national = 100) and peer-group median (cities, Tashkent
  districts, size bands; membership published). "Higher = worse" flagged.

### Phase 10.1 — Regional inequality analysis (local)
- Population-weighted/unweighted Gini, CV, p90/p10, concentration and
  Theil between/within-region decomposition for 13 indicators, sigma/beta
  convergence. Industry per capita most unequal (Gini 0.620); wage Gini
  diverging 0.136 → 0.185 (2017–2025). Five-language note: inter-district
  inequality is not household inequality.

### Phase 10.0 — Demographic projections (local)
- Trend projection 2027–2035 from the 2026 base (39,023,600): shrinkage
  growth (0.5 district + 0.3 region + 0.2 national), ±0.5pp scenarios,
  post-break estimation windows, dashed line and band, backtest MAPE 1.67%
  at five years with disclosed under-prediction bias. Not cohort-component
  (no district age–sex data); UN WPP context gap stated.

### Phase 9.1 — Open Budget integration (local)
- openbudget.uz blocks automated access (403, no documented API); nothing
  scraped or bypassed. National season aggregates 2023-1–2025-2 and
  regional allocated funds 2026-1 published from a CC BY 4.0 compilation,
  flagged secondary; allocated ≠ executed. District/mahalla projects,
  votes and execution remain documented gaps with a draft MEF data request.

### Phase 9.0 — Public finance (local)
- No district budget series passes admission in structured open sources
  (SIAT has no finance section; OpenBudget blocked; kengash decisions are
  plans/documents). Regional local-budget execution (2018, 2023, no
  interpolation) and national education/health expenditure (2016–2025)
  published as labelled context. Registry reached 100 indicators.

### Phase 8.3 — Social infrastructure (local)
- SIAT section 2 inventoried: 873 annual datasets geography-verified (43
  district, 220 regional, 602 national). 25 district series published
  (pupils, hospitals/doctors/beds, vaccination, disease incidence, housing
  stock and rooms, commissioned facilities/networks); schools, teachers
  and preschool are regional-only and published as regional context.
  Placeholder all-zero years dropped. Registry 92 indicators.

## Released to the live site (through Phase 8.2)

### Phase 8.2 — Additional economic indicators (PR #13, live 2026-12-22)
- SIAT section 1 inventoried (507 annual datasets geography-verified); 12
  district series (industry, investment, construction, commissioned
  housing, market services, exports/imports, small business), nominal
  labelled; GRP/agriculture regional context only; district agriculture
  output excluded as all-zero placeholder. Registry 55 indicators.
  `economy_context` files still await the workflow copy line (embedded
  copies used).

### Phase 8.1 — Administrative history (PR #12, live 2026-12-22)
- 20 events (12 formations, 5 boundary transfers, 2 renames, 1 merger)
  with legal-act/effect/break years distinct and confidence labelled;
  13/14 series breaks explained; profile timeline, chart break markers,
  former-name search (Töytepa → Nurafşon, Böz → Böston).

### Phase 8.0 — Historical data expansion (PR #11, live 2026-12-22)
- Honest district data stops at 2010 (verified at source); national-context
  population/births/deaths published from 1991, labelled not-a-district
  value; pre-2010 district sources catalogued as gaps (1989 census
  academic-only, yearbooks print/paywalled); crosswalk seed with 14 flagged
  breaks.

### Cleaner layout (PR #10, live 2026-12-22)
- Deleted homepage tiles, stacked sector sections, scroll-spy and duplicate
  navigation after maintainer feedback. One top row, district header with
  locator/inset/headlines, one sector row with a single visible panel;
  same row on the map page; `?sector=` deep links; no scroll jump.

### Sector-row navigation (PR #9, live 2026-12-22)
- Single-row sectors (Air · Land · Heat & water · Housing · Region) covering
  all 19 environmental indicators exactly once, fitting one line on desktop
  in five languages, swipeable on mobile.

### Map improvements (PR #8, live 2026-12-22)
- Small multiples, profile mini-maps, distinct semantic colour ramp per
  environmental indicator, smooth district zoom with neighbours muted and
  no page scroll/layout change, reset-to-country. (Homepage tiles from this
  phase were deleted in PR #10.)

### Phase 7.3 — Environmental dashboard (PR #7, live 2026-12-22)
- `map.html` dashboard over 19 environmental indicators: choropleth,
  ranking, distribution, trend vs median, spatial-support and
  official/modelled badges, five languages, honest geography enforced
  (regional = 14 regions, national uncoloured, point = no choropleth).

### Phase 7.2 — Satellite environmental indicators (PR #6, live 2026-12-22)
- Vegetation cover/change (Sentinel-2), summer land-surface temperature
  (Landsat, population-weighted, coverage-gated 177/205), built-up share
  (GHSL), climatic water deficit (TerraClimate), from Ochiq Mahalla layers;
  spread/coverage published; redundant/uncertain layers held back.

### Phase 7.1 — Official environmental statistics (PR #5, live 2026-12-22)
- SIAT section 3 inventoried (74 datasets: 16 district, 38 regional, 20
  national). District sewage/gas/hot-water/heating published; emissions,
  protected areas, forest and waste regional context; water withdrawal
  national context. Placeholder years dropped.

### Phase 7.0 — Historical air pollution (PR #4, live 2026-12-22)
- Population-weighted PM2.5 exposure 2015–2024 (ACAG V6.GL.03 via Ochiq
  Mahalla, GHSL 2025 weights), 204 districts + Namangan combined, modelled
  and kept separate from current Open-Meteo PM2.5.

### Foundations (PRs #1–#3, live 2026-12-22)
- Indicator registry and gaps register, five-language fixes and localised
  numbers, GRP per capita removed from headlines, official district names
  in four languages (Karakalpak null), multi-script search,
  region→district picker, regional locator with national inset, headline
  variables. Earlier phases 1.0–6.8.1 (database, SIAT collection, SOATO
  classification, boundaries, Pages infrastructure, maps, weather/PM2.5,
  historical explorer, automated SIAT pipeline) predate this changelog's
  detail; see `PROJECT_PROGRESS.md` and `docs/ROADMAP.md`.
