# Mobile QA — Phase 13.2 (2026-12-23, implemented locally, not merged/live)

Layout and sector taxonomy unchanged (proposal-first rule; Sobir's taxonomy
decision from Phase 13.0 still pending). All fixes are CSS in a
`Phase 13.2 mobile` block per page plus two `language.js` menu clamps,
guarded by `scripts/check_site.py`.

## Method

Headless Chromium (CDP device emulation, deviceScaleFactor 2) against a
staged copy of the repo plus the live `district_maps.geojson` /
`district_area.json` (not in repo; staged for QA only, not committed).
External requests (Leaflet CDN, Open-Meteo, OSM tiles, flag CDN) were
blocked, so Leaflet tile rendering and live current values remain
unverified headless — a real-device glance by Sobir is still needed.

Matrix: index.html × 5 languages (uz, cy, kaa, ru, en) × widths
320/360/390/430/768px; map.html and history.html × ru/kaa/en × same
widths (55 combinations). Plus every sector panel
(overview/air/land/heat-water/housing/regional) and the expanded data
centre at 320/390px in ru and kaa (28 combinations). DOM audit per view:
document horizontal overflow, elements extending past the viewport
(excluding intentional scroll containers: sector swipe row, data-centre
table scrollers), tap targets under 44px height, sub-12px text, tables
wider than their parent. Screenshots before/after at key views.

## Bugs found and fixed

1. **Environmental tables overflowed the page in Russian** — Land,
   Heat & water and Housing sectors overflowed by 52px at 320px; the
   Region sector by 61px at 320px and 47px at 390px. The
   Indicator|Year|Value|Map table had 341px min-content in a ~260px
   column; the year column broke letter-by-letter ("summer 2025").
   Fix: `table:has(.minicell){table-layout:fixed}` at ≤640px with fixed
   year/value/mini-map column widths (56/72/70px), 60px mini-maps,
   14px table font, tighter cell padding; generic mobile table
   compaction (14px, `overflow-wrap:break-word`) and, at ≤480px, a card
   transform of environmental rows (indicator/year/value left, mini-map
   right, header hidden) also fix the
   5-column inequality table in Region (419px min-content).
2. **history.html overflowed by 20px at 320px** in every language —
   the indicator `<select>` was fixed at 300px inside 24px page
   padding. Fix: mobile padding 12px, labels full-width, selects
   `width:100%;max-width:100%`, From/To year pickers side by side.
3. **Topbar wrapped into four rows** (~240px tall at 320px: brand,
   data-centre link, language, search). Fix: mobile grid
   `"brand lang" / "search search" / "data data"` on index and
   `"brand lang" / "hist hist"` on map; the language menu now opens
   from the right edge and is clamped with
   `max-width:calc(100vw - 24px)` (before, its 170px list extended to
   x=−34px at 320px in Russian).
4. **Tap targets under 44px**: mahalla name chips were 40px, topbar /
   map / footer / download standalone links 22px, language-menu buttons
   ~40px, checkboxes 13px. Fix: chips and standalone links
   `min-height:44px` inline-flex, menu buttons 44px, checkboxes 22px
   with 44px label rows (research-tools indicator list, map
   colourblind/fixed-breaks toggles, log-scale toggle). Inline links
   inside prose keep text height (WCAG inline exception); the audit
   still counts checkbox inputs themselves (22px) although their label
   row is the 44px target.
5. **Data-centre catalogue/codebook tables** (760px min-width in a
   horizontal scroller) had no orientation cue on phones. Fix: sticky
   header row and sticky first column with shadow, `max-height:70vh`
   with momentum scrolling, 44px download links and Definition
   summaries.
6. **Chart axis text illegible**: SVG charts use a 600-unit viewBox, so
   11px axis labels rendered at ~5px effective on a 320px phone. Fix:
   mobile CSS raises chart text to 25 viewBox units on index
   (population/national/PM2.5/inequality/scatter), 24 on map
   (histogram/trend), 30 on history (760 viewBox) — about 11px
   effective. Mini-map legends and locator labels unchanged.
7. **Map controls wrapped raggedly** (centred flex rows: checkboxes,
   play, slider, exports). Fix: two-column grid at ≤640px, checkboxes
   full-row, year slider full column width, map height
   `min(62vh,430px)`, ranking table fixed-layout (was 319px in a 302px
   parent at 360px in Russian).
8. **iOS focus zoom / text inflation guards**: form controls set to
   16px font, `-webkit-text-size-adjust:100%` on all pages; viewport
   meta verified present on all three pages.
9. **Anchor jumps hidden under the sticky sector bar**: sections and
   ids get `scroll-margin-top:78px`; sector swipe row gets scroll-snap
   and momentum scrolling.
10. **Headline tiles**: two-column grid with 8px gaps and 20px values
    at ≤640px (was auto-fit min 150px, uneven rows); locator/inset
    columns tightened to 2fr/1fr.

## Results after fixes

- Page horizontal overflow 0 in all 55 matrix combinations and all 28
  sector/data-centre combinations (sector buttons inside the swipe row
  and wide tables inside their scrollers excluded by design).
- Remaining sub-44px audit hits are checkbox inputs (22px inside 44px
  label rows) and inline prose links.
- Body font 16px; smallest UI text is the 12.5px benchmark context
  lines and 11px Tashkent-inset caption (graphical label).
- Screenshots inspected before/after: index ru 320 overview/land,
  ru 390 regional, en 390 chart, kaa 390 data centre, map ru 320 and
  en 390 controls, history ru 320.

## Page weight (bytes, before → after)

| File | Before | After |
|---|---:|---:|
| index.html | 493,614 | 496,977 |
| map.html | 343,519 | 345,311 |
| history.html | 7,436 | 8,027 |
| language.js | 125,203 | 125,248 |

No new requests added. Known slow-connection costs, unchanged this
phase: index.html + language.js ≈ 621 KB before data; the district
panel CSV (~944 KB) and boundary GeoJSON (~4.1 MB live) load on first
render for stats/locator/mini-maps; data-centre catalogue, codebook,
mahalla index and research-tools panel are already lazy-loaded.
Trimming the GeoJSON (simplification/quantisation) or deferring
mini-map geometry is the obvious next performance step — not done here
because boundary fidelity is a data decision for Sobir.

## Remaining / not verified

- Real-device glance still Sobir's: Leaflet tiles + district zoom,
  Open-Meteo current values, iOS Safari specifics (sticky sector bar,
  `:has()` table rules need iOS 15.4+; older Safari falls back to the
  pre-13.2 table layout), Android Chrome address-bar resize.
- Data-centre intro paragraph is not yet translated into Karakalpak
  (noted during QA; language-quality item, not mobile).
- Comprehensive browser/mobile QA remains "Implemented, not Verified"
  until the stack is merged, deployed and checked live.
