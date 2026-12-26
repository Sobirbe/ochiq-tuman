# Known limitations

Compact register; detail lives in `docs/GAPS.md`, `docs/ROADMAP.md`
and `version.json`.

- Karakalpak native review pending; Karakalpak district names not yet
  sourced and never invented (Uzbek Latin fallback shown).
- Boundaries are candidate research geometry (OSM/HDX), not official;
  205 boundary groups for 206 district codes (Namangan combined).
- District budgets and district GRP are not published; regional values
  are labelled context and never copied to districts.
- Most district series end in 2025; population reaches 2026. Years
  without observations are shown as missing, never carried forward.
- Early-year coverage is partial (193/206 districts in 2010) as
  districts were formed over time; see `docs/STATISTICAL_AUDIT.md`.
- Nominal money series are current prices, not inflation-adjusted.
- Population projections are a trend model, not cohort-component and
  not official statistics.
- Ecological analysis lives on Ochiq EcoAtlas; this site carries only
  headline PM2.5/temperature with a crosslink.
- Checker baseline (2026-12-26): `data/ochiq_tuman.xlsx` manifest
  size/sha256 stale and workbook codebook rows != registry —
  pre-existing, needs a data rebuild with its own approval.
