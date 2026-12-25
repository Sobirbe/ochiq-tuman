# Reproducibility

What a third party can and cannot rebuild from this repository
alone, stated plainly (2026-12-25 critical review, batch 4).

## Environment

Python 3.12. Pinned dependencies in `requirements.txt`
(shapely/pyproj for boundaries, openpyxl for the workbook, Pillow
for the og image). Everything else is the standard library.
`node --check` is used by the checker for inline scripts if Node
is present.

## Pipeline (order matters)

1. Source retrieval (network): SIAT series via
   `scripts/download_siat_series.py` / `build_siat_*.py`;
   environment via `scripts/build_siat_environment.py` (which
   applies `scripts/data_corrections.py` amenity cleaning).
2. Panel corrections: `python3 scripts/data_corrections.py`
   (dwellings swap, Asaka/2016 investment, amenity placeholders;
   see `docs/DATA_CORRECTIONS.md`). Idempotent.
3. IMRS registration: `python3 scripts/register_imrs_indicators.py`
   (transcribed Atlas tables in `scripts/build_imrs_*.py`).
4. Derived data, in order: `build_projections.py`,
   `build_inequality.py`, `build_benchmarking.py`,
   `build_composite.py`, `build_thematic_maps.py`,
   `build_environment_dashboard.py`, `build_definitions.py`.
5. Catalogue: `python3 scripts/build_data_centre.py`
   (codebook, workbook, manifest with checksums; the manifest's
   own size/sha256 are intentionally null — a file cannot carry
   its own verifiable checksum).
6. Static/SEO: `scripts/build_static_pages.py` (CI, into `_site`),
   `scripts/build_sitemap.py`, `scripts/build_og_image.py`.
7. Stamp + verify: `python3 scripts/bump_build.py` then
   `python3 scripts/check_site.py` (must print OK; it recomputes
   registry coverage, manifest checksums, composite/benchmarking
   samples, percentile formula, licence/staging honesty and the
   data-correction guards).

Boundaries/area are generated in CI
(`build_boundaries.py`, `validate_map_crosswalk.py`,
`build_area.py`) from the committed `data/boundary_source.geojson`.

## Not vendored — honest limits

- **PM2.5 district values**: ACAG grid + GHSL population weights
  were aggregated in the Ochiq Mahalla pipeline; the weights and
  rasters are not in this repo, so `pm25_district_2015_2024.csv`
  cannot be recomputed here from raw inputs. Method and sources
  are in the registry/codebook; exact ACAG citation/DOI remains
  unverified and is stated as such.
- **Satellite layers** (vegetation, LST, built-up, water deficit):
  aggregated upstream in Ochiq Mahalla; published values here are
  copies with coverage metadata, not recomputed here.
- **`data/SIAT_long.csv`** is an internal long-format working file
  covering only part of the panel indicators; it is not published
  and not listed in the manifest. The published panel
  (`data/SIAT_panel.csv`) plus `data/SIAT_dictionary.csv` (SIAT
  dataset codes/URLs) is the reproducible record: every panel
  series can be re-fetched from its SIAT URL and compared, then
  `scripts/data_corrections.py` re-applied.
- **Workbook / og-image.png** are binary and cannot be pushed
  through the GitHub App; CI regeneration lines are in
  `docs/DATA_CENTRE.md`. Until Sobir adds them, the deployed
  workbook predates 1.0.3 and og-image.png 404s (the SVG remains
  staged as fallback artwork, not referenced by og: tags).
- Karakalpak labels/definitions are drafted, native review
  pending; Karakalpak district names are 0/206, never invented.
