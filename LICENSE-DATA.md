# Data licence — Ochiq Tuman

The Ochiq Tuman **data compilation** — the indicator registry, codebook,
derived tables (benchmarking, inequality, composite, projections),
documentation and the selection/arrangement of published tables — is
licensed under the **Creative Commons Attribution 4.0 International
(CC BY 4.0)** licence: https://creativecommons.org/licenses/by/4.0/

Attribution: cite **"Ochiq Tuman project (2026), Ochiq Tuman — Open
District Data for Uzbekistan"** (with the version you used) with the
site/repository URL, and cite the underlying source of each figure
(named in the codebook) with its year, unit and spatial-support class.

## Carve-outs: what CC BY 4.0 does NOT cover

The compilation licence above covers only Ochiq Tuman's own
contribution. It does **not** relicense the underlying third-party
data, and no licence is claimed over them beyond the terms below.
Where a published table mixes compilation and underlying data, the
underlying terms govern the underlying values.

- **SIAT / stat.uz official aggregate statistics** (the district
  panel, classifier names, environment/economy/social series,
  national context): reusable **with attribution** under the
  stat.uz dissemination policy (see `docs/DATA_POLICY.md`). This is
  an attribution permission, **not** a CC BY licence, and Ochiq
  Tuman cannot grant CC BY rights over SIAT values.
- **IMRS/HSE Atlas (2026) tables** (adaptation rating p. 74; census,
  flood and urban-share context pp. 28, 52–54, including the CAREC
  Country Risk Profile flood table via the Atlas): transcribed
  **with attribution** to IMRS/HSE (and CAREC 2022 for the flood
  table). Attribution is not a licence: no CC BY or other reuse
  licence is claimed or granted over these tables; reuse beyond
  fair quotation is a matter for the Atlas publishers.
- **Ministry of Economy and Finance** published budget-execution
  data: reused with attribution; not CC BY.
- **ACAG PM2.5 and Ochiq Mahalla satellite layers** (Sentinel-2,
  Landsat, GHSL, TerraClimate, mahalla index): CC BY 4.0 components
  as stated in the codebook, with attribution to those sources
  required and underlying provider terms applying. The ACAG exact
  citation/DOI is unverified and stated as such.
- **Murtozaeva 2026 Open Budget compilation**: CC BY 4.0
  (compilation); the underlying portal statistics are official data
  reused with attribution.
- **Boundary GeoJSON** (`data/district_maps.geojson`,
  `data/boundary_source.geojson`, district area derived from it) is a
  derivative database of OpenStreetMap under the **Open Database
  License (ODbL) 1.0**, with HDX COD-AB (CC BY-IGO) and pdlpad/SOATO
  (CC BY 4.0) components. It is candidate research geometry, not
  official boundaries. See `docs/BOUNDARIES.md`.
- **Open-Meteo** current temperature/PM2.5 point values: Open-Meteo
  terms (CC BY 4.0 with attribution to Open-Meteo,
  https://open-meteo.com/); values are modelled, not stored series.
- **UN WPP 2024** national projection context: context only, under
  UN terms; not relicensed.

Static district pages, the data-centre manifest and `version.json`
summarise this as: compilation CC BY 4.0 with the carve-outs above;
boundaries ODbL. Any shorter "Data: CC BY 4.0" wording anywhere is
shorthand for this file and does not override the carve-outs.

Code is MIT-licensed; see `LICENSE`.
