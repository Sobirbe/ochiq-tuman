# Gaps register

Indicators that are not published here, and why. A gap is documented, never
filled by invention, interpolation or a substituted regional value. In the UI
these show as "not published", never zero.

| Indicator | Theme | Where it exists | Why not published | Roadmap |
|---|---|---|---|---|
| District GRP / GRP per capita | Economy | Regional (viloyat) level | Phase 8.2 verified: no district GRP in SIAT section 1 (507 annual datasets geography-checked, `docs/SIAT_ECON_INVENTORY.md`); regional GRP volume/growth published as regional context only, GRP per capita not shown on the profile (Sobir's decision), regional GRP never substituted for district GRP | If an official district series appears |
| Historical PM2.5 district series | Environment | Published Phase 7.0: population-weighted exposure 2015–2024 (ACAG via Ochiq Mahalla, GHSL 2025 weights) | Remaining: exact ACAG citation/DOI unverified; Namangan city+district combined group; not comparable with current Open-Meteo PM2.5 | 7.0 |
| Official ecological indicators | Environment | SIAT section 3 inventoried in `docs/SIAT_ENV_INVENTORY.md` (74 datasets: 16 district, 38 regional, 20 national) | District sewage/gas/hot-water/heating published Phase 7.1; emissions, protected areas, forest and waste are regional-only and shown as regional context, water withdrawal national context; housing-stock composition catalogued for Phase 8.3 | 7.1 done; 8.3 |
| Satellite vegetation / land / heat / water | Environment | Published Phase 7.2 from Ochiq Mahalla layers: Sentinel-2 vegetation fraction + change, Landsat summer LST (population-weighted, ≥50% coverage gate; 177/205 groups), GHSL built-up share, TerraClimate climatic water deficit | Remaining: MODIS NDVI/LST catalogued but not published (coarser, redundant; 8,015/5,900 eligible mahallas); PDSI 2024 not published (cross-product rainfall sign disagreement unresolved in source); ESA WorldCover land-cover composition and JRC Global Surface Water extent not yet aggregated — next step: download open tiles, zonal statistics over district polygons, licence/attribution check; night lights (VIIRS) not in Ochiq Mahalla layers | 7.2 done; 7.3 |
| District data before 2010 | Demography/economy | 1989 census raion table (GESIS ZA8463, academic-only access), Soviet/post-Soviet yearbooks (print/paywalled), CityPopulation regional census 1979/1989 (secondary) | No freely publishable district source; earliest defensible district year is 2010, national context published from 1991. Full inventory and exact next steps in `docs/HISTORICAL_INVENTORY.md` | 8.0 done; 8.1 crosswalk done — see `docs/ADMIN_HISTORY.md` (20 events, 13/14 breaks explained, Yangihayot 2022 partial; act texts for secondary-report events and pre-2010/smaller transfers remain gaps) |
| District agriculture output | Economy | Regional level; SIAT 1481 has district rows but zero for every district/year (placeholder) | Published as regional context (output per capita, growth) in Phase 8.2; district series excluded as placeholder zeros | If SIAT publishes real district values |
| District budgets | Public finance | Official budget publications | Not yet collected at district level with execution/allocation distinction | 9.0 |
| District names in Karakalpak (Latin/Cyrillic) | Reference | Karakalpakstan official sources (to be sourced) | Uzbek Latin/Cyrillic, Russian and English names for all 206 districts are sourced from the SIAT SOATO classifier (`data/district_names.json`); Karakalpak names are not in that source and remain null, never invented | 5.0 / 13.1 |
| Formal indicator definitions in five languages | Reference | — | Registry records mark `definition_status: pending`; Karakalpak labels await native review | 13.1 |
| Supplementary mixed-source observations (8,296) | Various | Local research database | Provider-specific reuse terms not verified; see `docs/DATA_POLICY.md` | When terms verified |
| Emissions inventories, groundwater, biodiversity at district level | Environment | Regional/national or basin level | No honest district split; publish at native geography as regional/national context if at all | 7.1–7.2 assessment |

Admission test for closing a gap: district granularity or an honest
spatial-support class, identifiable source and licence, definition and unit,
stated coverage, an update path, five-language labels or a marked translation
gap. See `docs/ROADMAP.md`.
