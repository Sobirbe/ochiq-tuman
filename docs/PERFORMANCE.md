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
