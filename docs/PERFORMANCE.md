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

## 2026-12-31 lab run

Lighthouse 12.8.2, default mobile emulation and simulated throttling, headless Chromium, local gzip server (not GitHub Pages). Third-party hosts (map library, flags, weather) were blocked in the test environment, so the map figures omit the Leaflet map itself. Lab values, not field data; INP was not measured.

| Page | Performance | Accessibility | SEO | LCP | CLS before → after | Total blocking |
|---|---|---|---|---|---|---|
| Home | 84 | 100 | 100 | 3.2 s | 0.145 → 0.128 | 240 ms |
| District profile | 51 | 100 | 100 | 5.8 s | 0.467 → 0.225 | 640 ms |
| Map | 65 | 100 | 100 | 5.8 s | 0.571 → 0.181 | 240 ms |
| Comparison | 92 | 100 | 100 | 3.3 s | 0.333 → 0 | 70 ms |

Targets not met: LCP ≤ 2.5 s on all four pages; CLS ≤ 0.1 except comparison; performance ≥ 85 except comparison. The main cause of the profile figure is the single large page with inline data and script; splitting it is the next step. An automated accessibility score does not establish WCAG 2.2 AA conformance.

Second run the same day, after the translation change (same lab setup): home 86 (LCP 3.3 s, CLS 0.127, blocking 140 ms), profile 57 (LCP 5.8 s, CLS 0.173, blocking 510–520 ms; was 690 ms immediately before), map 66 (LCP 5.9 s, CLS 0.181, blocking 200 ms). Profile and map LCP did not improve; their targets are still not met.

## 2026-12-31 third pass: early headline figures

Changes: headline figures are written into the page at deploy (`scripts/build_headline.py`) and drawn before the data files load; map boundaries load after the page; number formatters are cached; space is reserved for parts that arrive late.

| Page | Lighthouse performance | LCP | CLS | Total blocking |
|---|---|---|---|---|
| Home | 86 → 94 | 3.3 → 2.5 s | 0.127 → 0 | 140 ms |
| District profile | 57 → 71 | 5.8 → 4.2 s | 0.173 → 0.014 | 530 ms |
| Map | 66 → 73 | 5.9 → 6.1 s | 0.181 → 0.021 | 210 ms |

Same lab setup as above; accessibility 100 on the three pages (SEO not rerun). A second measure with applied throttling (412×823, 150 ms latency, 200 kB/s, CPU ×4) puts the profile headline figures at about 0.6 s (5.3 s before). The two methods differ widely, and neither is field data.

Still not met: profile and map LCP ≤ 2.5 s and performance ≥ 85. Most of the remaining delay is script execution, mainly `language.js`.

## 2026-12-31 fourth pass: draw only what is on screen

Small indicator maps are drawn only when their tab is open (and before printing), the landing map only when the landing page is shown, map extents are cached, and the map page's data parsing no longer searches column names on every row.

| Page | Lighthouse performance | LCP | CLS | Total blocking |
|---|---|---|---|---|
| Home | 94 | 2.5 s | 0 | 120 ms |
| District profile | 71 → 79 | 4.2 → 4.1 s | 0.014 | 530 → 260 ms |
| Map | 71 | 5.9 s | 0.021 | 300 ms (map run-to-run scores 70–73) |

Profile and map are still short of LCP ≤ 2.5 s and performance ≥ 85. The pages carry large inline data and script; closing the gap needs those moved into separate deferred files, which also means changing the build scripts that write into the pages. Lighthouse attributes long tasks to `language.js`, but a CPU profile shows the cost was mainly map drawing.
