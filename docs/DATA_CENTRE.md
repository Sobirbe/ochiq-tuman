# Research data centre (Phase 12.0)

Live since PR #14 (2026-12-23); every catalogue file deploys under
`/data/` (IMRS files since a9bb17b, 2026-12-25). The internal
`SIAT_long.csv` working file is not published and is not listed in
the manifest as a download.

The data centre is the eighth profile tab in `index.html`, after Region
(short tab label "Data" / "Ma’lumotlar" / "Данные", full "Research data
centre" heading inside; top-row link and landing download task open it,
deep link `?sector=datacentre`, legacy `#datacentre` alias kept), not a
new page: a new HTML page would not deploy until the Pages workflow
copies it. The catalogue lazy-loads only when the tab is opened
`data/data_manifest.json`, with search and format filter in five languages.

## What is published

- **Catalogue**: 26 datasets in `data/data_manifest.json` — names in five
  languages, description, geography/spatial support, years, row counts,
  every file with format, size, SHA-256 checksum (except the manifest
  itself), updated date, source, licence/attribution and documentation
  link. Download links are relative `data/…` paths; every catalogue file is deployed.
- **Codebook**: `data/codebook.csv` / `data/codebook.json` for all 135
  registry indicators — five-language labels, unit, polarity, spatial
  support, quality flag, calculation, coverage, source URLs, licence.
  Formal definitions were **drafted in five languages in Phase 13.1**
  (`definition_uz/cy/en/ru/kaa`, from registry fields only) and are flagged
  native-review-pending; source methodological definitions for official
  series are not yet reproduced and none are invented.
- **Excel**: `data/ochiq_tuman.xlsx` (openpyxl; README, codebook, panel,
  dictionary, economy/social/finance/openbudget/historical context,
  composite sheets). Regeneration is byte-identical (fixed zip timestamps
  and document dates). **Pending (1.0.3):** the workbook is binary and
  the GitHub App cannot push it, so the deployed copy predates the
  1.0.3 data corrections. Permanent fix — add these two lines to
  `.github/workflows/pages.yml` (Sobir; Muse cannot edit workflows):
  change the pip line to
  `pip install shapely==2.1.2 pyproj==3.7.2 openpyxl`
  and add before the "Stage public files" step:
  `- run: python scripts/build_data_centre.py`
  The staging step then copies the freshly regenerated workbook (and
  codebook/manifest) instead of the committed copies.
- **GeoJSON boundaries**: `data/district_maps.geojson` is generated in CI
  from the committed `data/boundary_source.geojson` — an OpenStreetMap
  (ODbL) / HDX COD-AB (CC BY-IGO) / pdlpad (CC BY 4.0) planar partition,
  205 research groups; construction and audit in `docs/BOUNDARIES.md`.
  Candidate boundaries, **not official administrative boundaries**; the
  deployed file is simplified in CI, so the manifest carries no local
  checksum for it (same for `data/district_area.json`).
- **Citation**: in the manifest and on the page — cite Ochiq Tuman plus
  the underlying source named in the codebook for every indicator used.
- **Static-file API**: no server API. Deployed files live at
  `/data/<file>`; district profiles deep-link as
  `?soato=<SOATO>&lang=<uz|cy|en|ru|kaa>`; maps as
  `map.html?indicator=<id>&soato=<SOATO>&year=<YYYY>&lang=<lang>`; every
  catalogue file is also at
  `https://raw.githubusercontent.com/Sobirbe/ochiq-tuman/main/data/<file>`.
- **Excluded**: `data/SIAT_long.csv` (6.1 MB internal working file) is
  not a published table — publish only explicitly approved tables
  (`docs/DATA_POLICY.md`).

Regenerate with `python3 scripts/build_data_centre.py` (idempotent;
verified byte-identical across runs). `scripts/check_site.py` verifies
manifest checksums/row counts/sizes against the files, codebook =
registry, workbook sheets, licence carve-outs and staging honesty.

## Pages workflow staging — reconciled (2026-12-25)

The local `.github/workflows/pages.yml` copy list matches the live
deploy (the IMRS line added via the browser in a9bb17b is in the
local file; pushing the local workflow would not unpublish
anything). Current staging lines:

```bash
cp data/SIAT_panel.csv data/SIAT_dictionary.csv build/district_area.json _site/data/
cp data/economy_context.csv data/economy_context.json data/social_context.csv data/social_context.json data/finance_context.csv data/finance_context.json data/openbudget_context.csv data/openbudget_context.json data/population_projections.csv data/population_projections.json data/inequality.csv data/inequality.json data/benchmarking.csv data/benchmarking.json data/composite.csv data/composite.json data/thematic_maps.json data/mahalla_index.json data/mahalla_index.csv data/codebook.csv data/codebook.json data/data_manifest.json data/ochiq_tuman.xlsx _site/data/
cp data/imrs_rating.json data/imrs_rating.csv data/imrs_context.json data/imrs_context.csv _site/data/
cp version.json sitemap.xml robots.txt og-image.svg _site/
cp data/indicator_registry.json data/district_names.json data/environment_dashboard.json data/environment_official.csv data/environment_official.json data/environment_satellite.csv data/environment_satellite.json data/pm25_district_2015_2024.csv data/pm25_district_2015_2024.json data/historical_context.csv data/historical_context.json data/admin_crosswalk.json _site/data/
```

Still pending Sobir's workflow edit (Muse cannot edit workflow
files; exact lines, add/replace as marked):

1. Workbook regeneration in CI (binary cannot be pushed via the
   GitHub App): **replace** the pip line with
   `pip install shapely==2.1.2 pyproj==3.7.2 openpyxl`
   and **add** before "Stage public files":
   `- run: python scripts/build_data_centre.py`
2. Social-preview PNG (batch 3): **add** `og-image.png` to the
   `cp version.json …` line above.
3. Optional: stage `docs/` (`cp -r docs _site/`) — not required;
   UI citations now link to the repository instead.
