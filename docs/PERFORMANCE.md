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
