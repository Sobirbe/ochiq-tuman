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
| 8.3 | Social infrastructure | Education, healthcare, utilities and public services |
| 9.0 | Public finance | District budgets, expenditure and revenue |
| 9.1 | Open Budget integration | Participatory budgeting and winning projects |
| 10.0 | Demographic projections | Population forecasts with transparent assumptions |
| 10.1 | Regional inequality analysis | Disparities, concentration and convergence |
| 10.2 | District benchmarking | Compare districts with regional and national averages |
| 10.3 | Composite development indicators | Transparent multidimensional development indices |
| 11.0 | Advanced thematic maps | Interactive choropleth maps for statistical indicators |
| 11.1 | Ochiq Mahalla integration | Navigate between district and mahalla profiles |
| 12.0 | Research data centre | CSV, Excel, GeoJSON, codebooks and source documentation |
| 12.1 | Research tools | Descriptive statistics, correlations and panel-data exports |
| 13.0 | UI and UX redesign | Simplify navigation, typography and district profiles |
| 13.1 | Language quality | Professional proofreading of all five languages |
| 13.2 | Mobile optimization | Responsive maps, charts and smartphone navigation |
| 14.0 | Final quality assurance | Statistical, geographical, accessibility and performance testing |
| 15.0 | Public release | Documentation, attribution and long-term maintenance |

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
