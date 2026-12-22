# Historical data inventory (Phase 8.0)

Checked 2026-12-22 against SIAT source datasets directly (not the panel),
the SIAT catalogue sections 4–5, and public census/yearbook sources.
Principle: push as far back as sources honestly allow; publish only what
passes admission (district granularity or honest spatial support, source
and licence, definition continuity, no placeholder zeros). Everything
else is catalogued here with the exact next step.

## Earliest defensible year per published indicator

| Indicator | Geography | Earliest year | Coverage | Status |
|---|---|---|---|---|
| population, births_rate, net_migration, age65_share, kids_3_5, kids_7_13, unemployment, employed, enterprises_rate, new_firms_rate, doctors_rate, beds_rate, outpatient, water_share, retail_pc | district | 2010 | 206 districts (later-formed districts start at formation) | published (existing panel) |
| wage | district | 2017 | 206 | published; SIAT dataset 500 starts 2017 |
| services_pc | district | 2020 | 206 | published; SIAT dataset 3414 starts 2020 |
| gas_share | district | 2010 | 206 | published Phase 7.1 |
| sewage_share | district | 2016 | 206 | published; 2010–2015 are placeholder zeros for every district, dropped |
| hot_water_share, heating_share | district | 2016 | 206 | published; datasets start 2016 |
| emissions, protected areas, waste (regional context) | regional | 2010 | 14 regions | published as regional context |
| forest_area | regional | 2013 | 13 regions | published as regional context |
| water_withdrawal_total | national | 2013 | national | published as national context |
| national_population | national | **1991** | national, 21 points (1991/1995/2000/2005, then annual) | **published Phase 8.0** |
| national_births, national_deaths | national | **1991** | national, 12 points (sparse pre-2020 as published) | **published Phase 8.0** |

SIAT district datasets were verified at source: every core district
dataset starts in 2010 (or later, above). There is no pre-2010 district
series in SIAT to extend. SIAT sections 4–5 ("30-year macro
indicators", 61 datasets) reach 1991 but are **national-only** (one row,
code 1700) — published above as national context, never copied into
districts. Sparse pre-2010 points are shown as published; no
interpolation.

Placeholder-zero trap confirmed at source: districts formed after 2010
carry 0.0 in SIAT for pre-formation years (e.g. Bo'zatov 2010–2019).
The panel already stores these as missing; the checker now guards that
no published population value is zero.

## District-level pre-2010: catalogued gaps

| Source | What exists | Why not published | Exact next step |
|---|---|---|---|
| 1989 USSR census, raion table (GESIS ZA8463, DOI 10.4232/1.10311) | Resident population by raion/city for Uzbek SSR, 12 Jan 1989 — the only raion-level table in the census publication | GESIS access category A: released for academic research and teaching, download after registration; republication licence not clear | Sobir registers at GESIS, downloads ZA8463 Table 1-3, checks terms for republication with attribution; then crosswalk 1989 raions (155 districts then vs 206 units now) before any publication |
| 1979 USSR census | Regional populations published; district tables in print volumes | No freely accessible district table found | Locate «Итоги Всесоюзной переписи населения 1979 года» Uzbek SSR volume via National Library / stat.uz library (lib.stat.uz); digitise with provenance |
| Soviet yearbooks «Народное хозяйство Узбекской ССР» (annual, to 1990) | Republic/regional series, some district tables | Print; one scanned 1990 volume found on a third-party site with unclear licence | Obtain via library; check which tables are district-level; licence/provenance review before digitising |
| 1990s–2000s «Statistical Yearbook of Uzbekistan» / «Uzbekistan in Figures» / «Demographic Yearbook» | Regional series; district population in some editions | Yearbooks sold, only tables of contents free online (per CAMGDP source profile) | Purchase/request editions 1995–2010 from National Statistics Committee; extract district population tables if present |
| CityPopulation (secondary) | District estimates 2015–2025; regional census 1979/1989 and 2000 estimates | Secondary aggregator, licence not open; district series starts 2015 | Use only as a cross-check for regional census figures, labelled secondary, never as official district data |
| data.egov.uz | District datasets, current vintage | No pre-2010 district series identified | Re-check when portal adds archival datasets |

Earliest defensible district year therefore remains **2010** for every
district indicator; earliest national context is **1991**. Regional
census benchmarks (1979/1989) exist but only via secondary sources with
unclear republication terms, so they are not published here.

## Administrative crosswalk seed (for Phase 8.1)

`data/admin_crosswalk.json`, built by `scripts/build_historical.py`:

- **13 formations** with first panel year: 12 stated verbatim in SIAT
  dataset metadata notes (Bo'zatov 2020, Taxiatosh 2018, Shahrisabz city
  2018, G'ozg'on 2020, Bandixon 2020, Nurafshon 2018, Ohangaron city
  2018, Yangiyo'l city 2018, Toshkent district 2018, Xiva city 2018,
  Tuproqqal'a 2021, Yangihayot 2021) plus Ko'kdala (first year 2023,
  formation act to confirm).
- **14 series breaks** in 14 districts detected as >12% year-on-year
  population change (e.g. Zangiota −65.2% in 2018 when Toshkent district
  was formed; Chiroqchi −38.4% in 2023 when Ko'kdala split). Flagged in
  the profile Overview and history explorer as "boundary change: series
  break, not growth". Official acts still to be cited per event in
  Phase 8.1; series are flagged, never spliced or back-cast.
