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
| 7.3–15.0 | Roadmap phases | Not started — see `docs/ROADMAP.md` |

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
