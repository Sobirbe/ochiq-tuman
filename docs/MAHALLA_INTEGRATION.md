# Phase 11.1 — Ochiq Mahalla integration

Navigate from a district profile to the profiles of its mahallas on
[Ochiq Mahalla](https://ochiq-mahalla.fly.dev) (Sobirbe/ochiq-mahalla), and
specify the reverse link for that site. Implemented locally 2026-12-23,
stacked on Phase 11.0, not merged/live.

## Verified link scheme (checked live 2026-12-23)

- Mahalla profile deep link: `https://ochiq-mahalla.fly.dev/mahalla/<mahalla_id>`
  with optional `?lang=uz|uzc|kaa|ru|en`. The site sitemap lists **9,471**
  profile URLs whose IDs are exactly the IDs in this dataset; a sample
  profile (`/mahalla/52?lang=en`, Yangi Vag‘ashti, Urgut tumani) returned
  200. Language codes map from Ochiq Tuman as uz→uz, cy→uzc, kaa→kaa,
  ru→ru, en→en.
- Not linked, because they no longer exist as pages: the mahalla index
  `/mahalla` and district pages `/tuman/<code>` both 301-redirect to the
  Ochiq Mahalla home page (retired Dec 2026 in favour of this district-level
  project, per `app.py`). The fallback link therefore goes to the site root
  with the visitor's language.
- Cross-origin data fetch from Ochiq Mahalla is not used: its passport JSON
  (`/assets/passport/d/<code>.json`) sends no CORS header, so the index is
  published here as our own data file instead.

## What is published

- `data/mahalla_index.json` (~244 KB): 205 district groups, 9,471 mahallas
  (ID + name as sourced, Uzbek Latin), per-group count and modelled ranges —
  PM2.5 2024 (ACAG V6.GL.03) min–max and Sentinel-2 vegetation cover
  summer 2025 min–max. Lazy-fetched by the profile page only.
- `data/mahalla_index.csv`: one row per mahalla with district code, modelled
  PM2.5/vegetation values and profile URL.
- Embedded in `index.html`: summary only (count + ranges per group, ~7.6 KB),
  so the block shows the count and ranges even before
  `data/mahalla_index.json` is added to the Pages workflow copy list; the
  name list then shows a fallback link to Ochiq Mahalla instead of breaking.
- Registry: `mahalla_count` (context tier, derived). The PM2.5/vegetation
  ranges are the spread of already-registered modelled indicators, not new
  indicators. `mahalla_count` is excluded from the thematic-map catalogue
  (navigation count, not a choropleth variable), documented in
  `data/thematic_maps.json`.

## Honest-geography and provenance rules

- **Namangan city + Namangan district** share one mahalla group
  (`1714401+1714212`, 168 mahallas) in the source data. Both district
  profiles show the same combined list, labelled as combined, never split
  or duplicated in counts: 205 groups sum to 9,471.
- Every mahalla belongs to exactly one district group (checker-enforced).
- Boundaries **predate the 2025 mergers** and are not official cadastral
  boundaries (Ochiq Mahalla README); the count is a navigation aid, not an
  official register count. This is stated under the list in five languages.
- Names are as sourced (`name_lat`); no Cyrillic/Russian/Karakalpak mahalla
  names are invented. Search on the profile is case- and
  apostrophe-insensitive over the sourced names.
- PM2.5 and vegetation ranges are modelled estimates, labelled as such;
  they describe spread within the district, not measurements at a place.
- Source data CC BY 4.0 (Ochiq Mahalla data licence); build script
  `scripts/build_mahalla_index.py` takes the two source files as arguments
  (not vendored here), as in Phases 7.0/7.2.

Examples (checker/spot-verified): Nukus city 71 mahallas, PM2.5 2024
17.50–22.02 µg/m³; Urgut tumani 120 mahallas, 17.49–33.22 µg/m³; Namangan
combined 168 mahallas, 30.84–45.81 µg/m³.

## Reverse-link specification (for ochiq-mahalla, not edited here)

On each mahalla passport, link back to the district profile:

```
https://sobirbe.github.io/ochiq-tuman/?soato=<district SOATO>&lang=<uz|cy|kaa|ru|en>
```

- `<district SOATO>` is the mahalla's `dist_code`; for the Namangan combined
  group use the specific district if known, else `1714401` (city) — the
  profile labels the combined mahalla list either way.
- Language mapping from Ochiq Mahalla: uz→uz, uzc→cy, kaa→kaa, ru→ru, en→en.
- Suggested label: "District profile on Ochiq Tuman" (five languages).
- The `?soato=` parameter is implemented in `index.html` (district is
  pre-selected on load); sector state can be added with `&sector=`.

## Remaining gaps

- Mahalla names in Cyrillic/Russian/Karakalpak (source has Latin only).
- Post-2025-merger boundaries and an official mahalla register count.
- `data/mahalla_index.json` / `.csv` deploy as files only after Sobir adds
  them to the Pages workflow copy line (embedded summary + fallback link
  work meanwhile).
