# Research data centre (Phase 12.0)

Live since PR #14 (2026-12-23); catalogue files deploy under `/data/` except the pending-deploy files listed at the end (imrs_rating, added in 1.0.1; imrs_context, added in 1.0.2).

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
registry, workbook sheets, and the pending-deploy list.

## Workflow copy line — full accumulated list (Sobir)

Muse cannot edit workflow files. Files below exist in the repository and
work via embedded copies or raw links, but 404 under `/data/` until added
to the "Stage public files" step of `.github/workflows/pages.yml`.
Paste-ready line (add alongside the existing `cp` lines, do not replace
them):

```bash
cp data/imrs_rating.json data/imrs_rating.csv data/imrs_context.json data/imrs_context.csv _site/data/
cp data/economy_context.csv data/economy_context.json data/social_context.csv data/social_context.json data/finance_context.csv data/finance_context.json data/openbudget_context.csv data/openbudget_context.json data/population_projections.csv data/population_projections.json data/inequality.csv data/inequality.json data/benchmarking.csv data/benchmarking.json data/composite.csv data/composite.json data/thematic_maps.json data/mahalla_index.json data/mahalla_index.csv data/codebook.csv data/codebook.json data/data_manifest.json data/ochiq_tuman.xlsx _site/data/
```

The first line is the only pending one (imrs_rating, 1.0.1; imrs_context, 1.0.2); the second is the 23 files accumulated over Phases 8.2–12.0, already deployed. Once deployed, the
catalogue's pending-deploy marks can be cleared by updating `DEPLOYED`
in `scripts/build_data_centre.py` and regenerating.
