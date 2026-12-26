# Performance

First-load weights (gzip, as served by GitHub Pages), measured
2026-12-23 before/after the performance pass.

| Landing (first visit) | Before | After |
|---|---:|---:|
| index.html | 128 KB | ~125 KB |
| language.js | 45 KB | 45 KB |
| district_maps.geojson | 569 KB | ~228 KB |
| SIAT_panel.csv | 371 KB | deferred (profile/interaction) |
| district_area.json | 4 KB | 4 KB |
| **Total initial** | **~1,117 KB** | **~402 KB** |

Changes: display boundaries coverage-simplified (0.002°, shared
borders preserved; full source in repo, area from full source);
district panel lazy-loaded only for a profile (deep link / returning
visitor) or first search/picker/map interaction — landing search and
pickers work from embedded district names. Data centre, codebook,
research tools and mahalla index were already lazy. Cache-busting
build stamp (PR #23) preserved; run `python3 scripts/bump_build.py`
after site/data changes (`check_site.py` enforces).

## Profile/map pass (2026-12-23)

Embedded context duplicates removed from the HTML; the same data is
fetched as versioned JSON (`otUrl`) only when a tab needs it:
composite + benchmarking on Overview, social context + projections on
People, economy context on Economy, finance + Open Budget on Budget,
economy/social/inequality on Region. Map catalogue
(environment_dashboard.json + thematic_maps.json) loads in parallel
before map init. Builders now write lazy declarations, not embedded
blobs; `check_site.py` guards the lazy loaders.

| Gzip | Before | After |
|---|---:|---:|
| index.html | 131 KB | 73 KB |
| map.html | 102 KB | 21 KB |
| Landing initial (index+language+geojson+area) | ~407 KB | ~349 KB |
| Profile Overview context fetched | embedded | composite 22 KB + benchmarking 2 KB |
| Deferred until tab opened | — | projections 17 KB, inequality 12 KB, contexts ~4 KB |
| Map catalogue fetched | embedded | environment 42 KB + thematic 39 KB (parallel, cacheable) |

Total bytes for a full profile/map session are similar; the win is
HTML parse time, landing weight, per-tab deferral and separate
caching of the JSON files.

Phase 15 baseline 2026-12-26: index.html/language.js/history.html/map.html byte sizes recorded in PROJECT_PROGRESS checkpoint; on-demand data loading and build-stamped assets already in place. LCP/CLS/INP require real-browser measurement — not claimed from code changes.

## Phase 15 benchmark (2026-12-26, local, not shipped)

Method: `qa/phase15-17/benchmark.py` + `verify_perf.py` (Playwright
Chromium, loopback, `no-store`, external requests blocked and recorded;
gzip-9 computed offline). GitHub Pages gzip level, HTTP/2 and real-network
LCP/CLS/INP are **not** measured here and are not claimed. The QA
`district_maps.geojson` is `boundary_source.geojson` verbatim (567 KB
gzip); CI coverage-simplifies it (~228 KB gzip when last measured
2026-12-23), so scenario totals below use that CI figure and are
estimates, while file weights are exact.

| File | Bytes | Gzip-9 |
|---|---:|---:|
| index.html | 427,184 | 127,933 |
| language.js | 232,238 | 66,979 |
| map.html | 69,266 | 20,725 |
| history.html | 9,813 | 4,100 |
| data/SIAT_panel.csv | 940,376 | 362,422 |
| data/mahalla_index.json | 241,948 | 72,716 |
| data/codebook.json | 704,397 | 47,320 |
| data/environment_dashboard.json | 134,896 | 42,414 |
| data/thematic_maps.json | 155,384 | 38,774 |
| data/composite.json | 178,698 | 22,447 |
| data/indicator_registry.json | 865,811 | 55,665 |
| og-image.png (social only, never loaded in-page) | 109,560 | 105,209 |

Index inline composition (gzip): analytical-report script ~45 KB,
main profile script ~42 KB, embedded PM2.5 series ~12 KB, research
tools ~9 KB, mini-map/environment ~6 KB, CSS ~5 KB. `language.js`
carries all five languages plus Aral/river geometry for every visitor.

Scenario request sets (verified headless, no duplicates, no local 4xx):

- Landing: index + language.js + district_area + district_maps +
  flags/kaa.svg ≈ 427 KB gzip (with CI geojson estimate). Panel deferred.
- Profile (deep link): landing set + SIAT_panel (362 KB) + composite +
  benchmarking + mahalla_index (73 KB) ≈ +460 KB gzip.
- Map: map + language.js + environment + thematic + area + geojson
  ≈ 401 KB gzip + Leaflet CSS/JS and OSM tiles from CDNs (blocked in
  QA, not weighed).
- History: history + language.js + panel + dictionary ≈ 435 KB gzip.
- Data centre deep link: see fix 3 below.

### Safe fixes implemented (Phase 15, local only)

1. `<link rel="preload" as="script">` for `language.js?v=<build>` in
   all three pages — it was discovered at byte ~261k of index.html,
   after every inline script. Verified single download per page.
2. `<link rel="preload" as="fetch" crossorigin="anonymous">` for
   `data/district_maps.geojson?v=<build>` on index/map (landing map /
   locator geometry), `preconnect` to unpkg + tile.openstreetmap.org
   on map, `dns-prefetch` for the two Open-Meteo hosts on index/map.
   `scripts/bump_build.py` now stamps the geojson preload too;
   verified single download (a crossorigin mismatch would double it).
3. Research tools no longer load eagerly on data-centre open: panel +
   dictionary + district names + a second codebook fetch (~418 KB
   gzip) now wait until the Research tools section nears the viewport
   (scroll gate, same pattern as the catalogue). Verified: absent on
   deep-link load, loads on scroll ("Panel loaded: 3502
   district-years…"). Remaining duplicate: codebook is fetched once by
   the catalogue and again by research tools after scrolling — a
   shared text cache across the two IIFEs is the follow-up.
4. Checker guards (`scripts/check_site.py`): gzip-9 budgets
   (index ≤136 KB, language.js ≤71 KB, map ≤22 KB, history ≤4.4 KB —
   current + ~6%; raising one is a deliberate decision recorded here),
   preload/preconnect presence with the current build stamp, Leaflet
   pinned, no new render-blocking external assets, research-tools
   deferral. The older data-centre guard was updated to the new
   semantics (catalogue on open, research tools near-viewport).

Not done, deliberately: `defer` on language.js/Leaflet (inline init
scripts after them depend on execution order — architecture change,
not a safe win); splitting the ~45 KB-gzip report script or the five
languages out of language.js; panel CSV sharding/columnar format
(362 KB gzip and its parse dominate profile/history first load);
deferring mahalla_index (73 KB gzip, profile) until its section nears
the viewport; replacing the embedded PM2.5 blob (~12 KB gzip) with the
already-deployed `pm25_district_2015_2024.json` (6 KB gzip); TopoJSON/
quantisation of the geojson. Ranked next wins, in that order.

### Cache-busting audit

- Build stamp = SHA-256 over pages, language.js, flags, og-image.svg
  and every file in `data/` (except SIAT_long/boundary_source);
  `check_site.py` fails if stale. All same-origin data fetches go
  through `otUrl()` (`?v=<build>`); checker rejects `fetch("data/…`.
- HTML itself is unversioned: a returning visitor can hold old HTML
  (GitHub Pages cache lifetime) pointing at old-stamped assets — the
  stamp keeps that pair consistent, it does not force freshness.
- Unversioned same-origin assets: `flags/kaa.svg` (665 B),
  `og-image.png` (social crawlers only). Acceptable; note flag images
  for other languages come from flagcdn.com at runtime.
- The data-centre `fetchJson` fallback to
  `raw.githubusercontent.com/…/main/data/…` can serve data newer than
  the deployed HTML if the same-origin fetch fails — version skew is
  possible exactly when something is already broken.
- `data/advanced_analysis.json` (4.6 MB), `composite_diagnostics`,
  `forecast_validation`, `spatial_weights` and `data/geography/*` are
  not staged by `.github/workflows/pages.yml` and not fetched by any
  page: wiring them into the UI without a workflow edit (Sobir's, per
  standing rule) would 404 in production while working locally.
  Their changes do churn the build stamp (they are in `data/`), so
  editing unpublished analysis invalidates every visitor's cache.
- Leaflet 1.9.4 is pinned on unpkg but has no SRI hash; adding one
  needs the hash verified against the real file, not from memory.
