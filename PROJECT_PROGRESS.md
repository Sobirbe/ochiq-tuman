# Ochiq Tuman — project progress

## Repository initialization
- Preserve the Milestone 3 research archive as the import baseline; import and verify before publishing any statistics.
- Use National Statistics Agency (stat.uz / SIAT) as authority for administrative units and changes.
- Join observations by SOATO and reference year; preserve original codes and source provenance.
- Validate district polygons independently; never substitute points for boundaries.
- District profile: centered name, population, territory, population density, district GRP per capita where officially available, current temperature and PM2.5 with timestamps.
- Missing values must remain null; never substitute regional GRP for district GRP.
- Languages: Uzbek Latin, Uzbek Cyrillic, English, Russian.

## Pending
- Import research archive and verify counts/checksums.
- Validate boundaries and historical crosswalks.
- Implement profile API and interactive maps.
- Configure tests, refresh workflows and deployment.

## 2026-12-22 — Phase 6.7.6
- Offline run 51069299094 passed; pinned source archive 17550016034 verified.
- 18 raw series, 206 matching codes per series, 56,856 raw observations.
- 17 formulas reproduced: 27547 exact, 24160 rounding-compatible, zero reported differences or baseline omissions; 3 new candidates (water, retail, services).
- Not yet certified for publication: independently verify source units (especially beds and age65), historical zero placeholders, and three new candidates. Baseline unchanged.
- Next: metadata/unit audit, then guarded update pipeline; Phase 7 reuse Ochiq Mahalla PM2.5 (2015–2024) and discover official ecological series.
