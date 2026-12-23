# Phase 14.0 — Final quality assurance report

Date: 2026-12-23 (overnight, local only; stacked on Phase 13.2 `cc0ece8`,
not merged/live). Method: independent data recomputation in Python,
static HTML/script audit, and headless Chromium (CDP) against a staged
copy of the repo plus the live `district_maps.geojson` /
`district_area.json` (QA staging only, not committed). External services
(OSM tiles, Leaflet CDN, Open-Meteo, flag CDN) were unreachable from the
sandbox, which doubled as the CDN-failure error-state test. No layout or
sector-taxonomy changes.

## Summary

| Area | Verdict | Evidence |
|---|---|---|
| Statistical | Pass, 2 bugs fixed | Coverage, zeros, nominal, leakage, derived recompute (below) |
| Geographical | Pass, 1 bug fixed | 206/14, SOATO, names, Namangan combined, density |
| Functional | Pass | Deep links, search scripts, back/forward, exports, error states |
| Accessibility | Pass with notes | Headings, labels, focus, contrast (13.0), keyboard |
| Performance | Pass with risk | Weights/gzip below; GeoJSON is the slow-connection cost |
| Languages | Pass, 1 bug fixed | Five-language render matrix; untranslated-string fix |
| Reproducibility | 2 bug classes fixed | Definition-wiping and destructive regex regeneration |

## Bugs found and fixed

1. **Mixed-script homoglyphs in district names (13).** SIAT source names
   contained Latin `A` in Cyrillic names (Aндижон, Aмударё, Aсака,
   Aрнасой, Aнгор, Aнгрен), Latin `p` in Russian names (Улугноpский,
   Жондоpский, Заpафшан, Чиpчик, Маpгилан), Cyrillic `а` in English
   "Jalаquduk", and Cyrillic `е` in docs "tonnе". Fixed in
   `data/district_names.json`, embedded copies in `index.html` /
   `map.html`, `data/environment_dashboard.json`, docs; manifest
   regenerated; `scripts/check_site.py` now rejects mixed-script names.
2. **Untranslated boundary note.** "· Taxminiy tadqiqot chegaralari."
   never translated (leading separator defeated exact text-node
   matching). Wrapped in a `<span>`; verified "Approximate research
   boundaries." in the English DOM and no Uzbek leftovers in the
   visible English text scan.
3. **Regeneration wiped Phase 13.1 definitions.** Nine pre-13.1 build
   scripts (`build_siat_economy`, `build_siat_social`,
   `build_public_finance`, `build_open_budget`, `build_projections`,
   `build_inequality`, `build_benchmarking`, `build_composite`,
   `build_mahalla_index`) rewrote registry entries with
   `definition: None`. Each now preserves the on-disk definition and
   status. Verified: definitions 129/129 after re-running offenders.
4. **Destructive function-replacement regexes.** `build_projections`,
   `build_inequality` and `build_open_budget` replaced their draw
   function with `.*?` up to `function render`, deleting every later
   phase's functions in between (benchmarking, composite, mahalla) on
   re-run. Lookahead narrowed to the next function definition.
   Verified: re-running projections/inequality/benchmarking/composite/
   thematic/environment-dashboard/admin-history/definitions now leaves
   `index.html`/`map.html` byte-identical apart from the QA fixes
   above. Network-fetching builders (SIAT economy/social, finance,
   Open Budget) and `build_mahalla_index` (needs ochiq-mahalla source
   paths as arguments; bare run exits with IndexError) were patched
   but not re-run end-to-end offline.

## Statistical

- Registry: 129 indicators (74 district-measured, 6 district-aggregated
  grid, 2 point, 30 regional context, 17 national context; 81 official,
  29 derived, 8 modelled, 8 secondary, 3 modelled projection).
- Panel: 3,502 district-year rows, 206 districts, 2010–2026, no
  duplicate district-year. Registry coverage (observations, years,
  districts) matches the panel exactly for all 54 panel indicators.
- Placeholder/zero audit: no all-zero years in any panel column.
  Remaining zeros are measured zeros (commissioned facilities,
  incidence, exports) as documented per phase; missing stays empty.
- Nominal labelling: 18 indicators carry current-prices/nominal in the
  unit; wage/retail/services per capita state current prices in their
  five-language definitions (unit field alone reads "UZS" — minor,
  left as source unit).
- Regional leakage scan: every regional-context series in
  economy/social/finance/open-budget context files is keyed only by
  the 14 region codes; national series keyed `1700` (Open Budget by
  season). No district keys. Map: regional indicator ranks 14 rows,
  national indicator 1 row with empty legend.
- Derived recompute: doctors/beds per 10,000 reproduce from counts
  and population within rounding for all 3,175 observations.
  Official per-capita series (investment, exports) differ from
  year-end-population recomputation by a few percent — consistent
  with the source's average-population basis; published as source
  series, not recalculated.
- Break flags/crosswalk, composite, benchmarking, inequality and
  projections remain checker-recomputed on every `check_site.py` run.

## Geographical

- 206 districts in 14 regions, SOATO unique, region = SOATO prefix,
  names 206/206 in Uzbek Latin/Cyrillic, Russian, English;
  Karakalpak 0/206 (null, never invented).
- GeoJSON (staged live copy): 205 features, candidate-not-official
  provenance in properties. Area file: 206 entries; Namangan city +
  district combined with area null for both, so density is honestly
  missing there (204 densities computed; Nukus 1,229/km², max
  15,168/km², min 0.7/km²).
- Locator/inset/mini-maps render (24 SVGs on profile); Tashkent inset
  12 paths; mahalla links 71 for Nukus with verified
  `ochiq-mahalla.fly.dev/mahalla/<id>?lang=` pattern.

## Functional (headless Chromium)

- Five languages render on index (correct `html lang`, sector row,
  district names); overflow 0 at desktop and at 390px for all six
  sectors in Russian.
- Deep links: `?soato=1735401&sector=housing` opens Nukus/Housing;
  map `?indicator=wage&year=2025&class=jenks` legend/ranking 206
  rows/inset correct; invalid soato/lang/sector fall back gracefully
  with no exceptions.
- Search selects correctly for Нукус, 1735401, To‘ytepa (former name
  → Nurafshan), Qo‘qon, Kokand, Кумкурган, Юнусабадский. Note: search
  auto-selects the first match on each keystroke and filters the
  district dropdown; there is no suggestion list or aria-live
  announcement — usable, but a UX/a11y improvement candidate.
- Sector click updates `?sector=`; back/forward restore sector.
- Exports generated and inspected: map CSV (10,171 B) + PNG
  (263,021 B); research-tools panel long CSV (575,742 B) with
  metadata header; correlation default wage × retail pc r=0.679,
  ρ=0.423, n=206. Data centre shows 40 download links, pending-deploy
  files marked and pointing at raw GitHub. Manifest checksums/sizes
  all match files; Excel workbook 10 sheets, panel 3,503×58.
- Error states: Leaflet CDN/tiles/Open-Meteo unreachable — ranking,
  legend, inset, small multiples and exports still work, no console
  exceptions. Panel CSV 404 — profile shows "Unable to load data.",
  pickers disabled, no exceptions (h1 empty in that state).

## Accessibility

- One h1 on index/history; heading order h1→h2→h3→h4 without skips
  in the visible Overview; main/nav landmarks; skip link present.
- All visible inputs/selects labelled; no nameless buttons; images
  have alt; SVGs carry role/aria-label; duplicate IDs none.
- Sector buttons keyboard-focusable (tabIndex 0); focus-visible
  outlines and ≥44px targets from Phase 13.0; contrast AA (13.0
  table); reduced-motion CSS present. Map has no h1 by design
  (deleted in the cleaner layout; title element present).

## Performance

| Asset | Raw | Gzip |
|---|---|---|
| index.html | 497,002 B | 124,195 B |
| map.html | 345,323 B | 98,764 B |
| history.html | 8,027 B | 3,609 B |
| language.js | 125,248 B | 34,438 B |
| data/SIAT_panel.csv (lazy) | 943,673 B | 364,794 B |
| district_maps.geojson (live) | 4,065,890 B | 1,304,937 B |

First profile load ≈ index + language + panel + GeoJSON + area
≈ 1.83 MB gzipped ≈ 37 s at 400 kbps slow-3G, dominated by the
GeoJSON. Boundary simplification remains Sobir's fidelity decision;
no safe optimisation applied in this phase. Data-centre manifest,
codebook and mahalla index are lazy-loaded.

## Remaining risks / pending (not verified here)

- Real-device check: Leaflet tiles/zoom, Open-Meteo current values,
  iOS Safari (`:has()` 15.4+), Android Chrome — Sobir's phone glance.
- Live verification after the morning stack merge/deploy, including
  the 23-file workflow cp line (embedded/raw fallbacks meanwhile).
- Native review of Karakalpak (and other languages), Karakalpak
  district names 0/206, SIAT methodological definitions not yet
  reproduced for official series.
- Sobir decisions: sector taxonomy (13.0 proposal), composite equal
  weights, GeoJSON simplification, Open Budget/MEF district data,
  district budget series gap.
- Search UX: suggestion list + aria-live announcement candidate.
