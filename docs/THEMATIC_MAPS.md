# Phase 11.0 — Advanced thematic maps

Implemented locally 2026-12-23, stacked on Phase 10.3, not merged/live.
Generator: `scripts/build_thematic_maps.py` (idempotent) →
`data/thematic_maps.json`, embedded in `map.html` as `THEMATIC`
(checker-verified equal).

## Catalogue (114 indicators, grouped by theme in the picker)

- **54 district panel indicators** (demography, labour, economy, education,
  health, housing): metadata embedded; values lazy-loaded in the browser
  from the already-deployed `data/SIAT_panel.csv` on first statistical
  selection, so the panel (~0.94 MB locally) is not embedded in the page.
- **19 environmental indicators** from Phase 7.3 (`ENV_DASH`, unchanged
  sector row and small multiples).
- **35 regional/national context series** (economy, social, public finance,
  Open Budget seasons, national population/births/deaths from 1991): full
  series embedded compactly because the context files do not deploy as
  files yet (workflow copy line, Sobir-side). Open Budget periods are
  seasons (`2023-1` … `2025-2`), kept as seasons, never relabelled years.
- **Composite score + 4 domain scores** (snapshot, components 2024–2025).
- **Central population projection 2027–2035**, badged
  "Projection — not observed"; low/high scenarios stay on the profile.

Excluded registry entries (14, listed in the JSON): inequality and
benchmarking meta-indicators (they describe other indicators, not a
geography series), composite rank and sensitivity range, low/high
projection scenarios.

## Honest geography (unchanged rules)

District colours only for `district_measured` and
`district_aggregated_grid`; `regional_context` colours region areas and
ranks 14 regions; `national_context` is never coloured by district and
ranks one national row; `point_station` (current temperature/PM2.5) has
no choropleth. Namangan city + district share one polygon: district-
measured values show the polygon as no-data (both values ranked);
aggregated-grid values are the combined group, never split. Grey means
missing, never zero — including not-yet-formed districts in early years.

## No-data presentation and latest-available default (2026-12-23)

Missing polygons are grey-hatched (`#aeb9c4` with `#71808f` diagonal
hatch) on the Leaflet choropleth, Tashkent inset, small multiples,
profile mini-maps and PNG export — never near-white, so they cannot be
confused with the lightest data class or the background (including
colourblind palettes and the grey built-up ramp, where the hatch is the
distinguisher). The legend shows a hatched "No data (n)" entry only when
polygons are actually missing (n = missing map polygons; missing regions
for regional context). Hover/tap tooltips give the reason where
determinable from metadata, in five languages: district not yet in the
statistics (crosswalk formation effect year), series start/end (registry
years), LST satellite-coverage gate, Namangan combined polygon,
regional/national context; otherwise "Not published for this district in
this year". No reason is invented beyond that metadata.

Maps open on the current condition: the default year is the latest year
whose coverage is at least 90% of the indicator's fullest year
(`defaultYear()`), so a sparse/placeholder latest year never becomes the
first view; the badge reads "Latest available year: YYYY". Profile
mini-maps and small multiples likewise show the latest available
condition labelled with its year/period. Historical years remain
selectable and animatable, with grey hatch + legend + reason there.
Where the latest itself has genuine missing (LST gate, housing stock
ended 2018, Namangan combined polygon), the hatch and reason stay and
the year label makes clear it is latest available, not current.

## Classification, animation, export, inset

- Classification: quantile (default, equal count), equal interval,
  natural breaks (Jenks, exact dynamic programming, 5 classes),
  standard deviation (mean ± 0.5/1.5 SD), diverging centred on a stated
  neutral point (net migration and vegetation change 0; growth indices
  100; otherwise median). Vegetation change keeps its diverging default.
- **Fixed breaks across years** (default on): breaks are computed from
  all years pooled, so colours are comparable while animating. Off =
  each year classified on its own distribution. The note under the
  toolbar states this in five languages.
- Colourblind-safe toggle replaces per-indicator ramps with ColorBrewer
  YlGnBu (sequential) / RdBu (diverging); distinct per-indicator colours
  are the default and are suspended only under this toggle.
- Year slider + play/pause (0.9 s/year, stops at the last year).
- Export CSV: current indicator/year rows with a `#` metadata header
  (unit, spatial support and its meaning, quality, classification and
  breaks, source and URLs, boundary attribution, export date). Missing
  values are empty, never zero.
- Export PNG: 1400×920 choropleth rendered from the boundary GeoJSON
  (not a screenshot of tiles) with title, unit/support/classification,
  legend, Tashkent inset, source line and boundary attribution.
- Regional borders: the 14 region outlines are drawn stronger (dark,
  thicker) over district borders on the choropleth, small multiples,
  Tashkent inset, PNG export, landing map, profile locator/inset and
  mini-maps. No new data: district polygons are dissolved visually by
  SOATO region prefix — each region's district outlines are stroked and
  clipped to the region's exterior (SVG even-odd clip), so only the
  regional perimeter shows; internal district borders are clipped away.
  Boundaries remain approximate research boundaries, not official ones.
- Tashkent city inset on the map (12 districts, same classification,
  click to select) and in the PNG export. A full cartogram is deferred:
  the inset solves the legibility problem without distorting every
  district's shape; revisit only if users ask.
- URL state: `indicator`, `soato`, `year`, `class`, `cb`, `fixed`,
  `sector` (environmental indicators only), `lang`.
- GeoJSON now loads independently of the Leaflet CDN, so small
  multiples, inset and PNG export still work if the CDN is unreachable
  (found in headless QA; the Leaflet layer itself still needs the CDN).

## Page weight

`map.html` 171,369 → ~341,700 bytes (embedded catalogue 155,444 B:
context/composite/projection values + five-language metadata for 95
statistical indicators). Panel values are not embedded. If Sobir adds
`data/thematic_maps.json` to the Pages workflow copy line, the catalogue
can be lazy-fetched later and the embedding dropped; until then the
embedded copy is what makes the page work live.

## QA

`check_site.py` extended: embedded == file, catalogue + environmental +
excluded = registry exactly, panel years/coverage vs panel, context
values vs context CSVs, composite/projection values vs source files,
palettes distinct, toolbar/inset/export/animation code present.
Headless Chromium (CDP) desktop en/uz + mobile ru/kaa: picker
114 options in 11 theme groups, Jenks/equal legend switch, colourblind
swatch, animation 2017→2019 with slider sync, CSV+PNG downloads
generated and inspected, regional ranking 14 rows, national 1 row with
empty legend, inset 12 paths, mobile overflow 0. Spot-checks exact vs
panel (Nukus wage 2019 = 2,361,569; max wage 2025 Uchquduq 11,424,134).
Leaflet tiles/CDN and Open-Meteo remain unverifiable headless — Sobir's
phone glance still applies. Comprehensive browser/mobile QA pending.

## Regional borders, Aral Sea context and map frame (2026-12-23)

Regional borders are a softened slate overlay (roughly half the thickness
first shipped in PR #18, after Sobir judged them too dark and thick), still
clearly above district lines on the landing map, locator/inset, mini-maps,
thematic map, small multiples and PNG export.

The Aral Sea is shown atlas-style as basemap context only: remaining water
in soft blue and the bed exposed since the late 1950s in pale sandy tone
(dashed shoreline), on national maps with a five-language legend/note.
Geometry is Natural Earth 10m lakes + historic lakes (public domain,
generalised outlines, simplified for the web; dry bed = historic late-1950s
polygon minus remaining-water polygons), embedded in `language.js`
(`OT_ARAL`) so no extra deployed file is needed. It is not a surveyed or
current-year shoreline and never a data value; on choropleths it is
translucent so district colours stay readable. A future upgrade could use
JRC Global Surface Water for a dated satellite extent.

Maps carry a subtle clean frame (1px slate border, slight rounding) —
landing, locator/inset, mini-maps, small multiples, Leaflet container and
PNG export — not an ornate atlas frame.
