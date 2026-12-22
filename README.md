# Ochiq Tuman — Open District Data for Uzbekistan

A public district-level data observatory for Uzbekistan: every district and
district-level city, comparable socio-economic indicators with their sources,
interactive map, historical data and downloads.

**Live site:** https://sobirbe.github.io/ochiq-tuman/

Ambition, honestly qualified: every publicly available district indicator,
with its source. Completeness means every dataset at its honest geography —
see the spatial-support classes in `docs/ROADMAP.md`.

## Pages

- `index.html` — district profile: multi-script search, region-then-district
  picker, regional locator map with national inset, KPI cards, population trend,
  latest-statistics table, current temperature and PM2.5 (Open-Meteo, modelled)
- `history.html` — historical explorer: indicator, two districts, year range,
  chart, table, CSV download
- `map.html` — Leaflet district map (approximate research boundaries, not
  official administrative boundaries)
- `language.js` — five-language interface: O‘zbekcha (Latin), Ўзбекча
  (Cyrillic), Qaraqalpaqsha, Русский, English

## Data

- `data/SIAT_panel.csv`, `data/SIAT_long.csv`, `data/SIAT_dictionary.csv` —
  official SIAT (National Statistics Agency) district statistics, 206 units,
  joined by SOATO code and year. Missing values stay missing, never zero;
  regional GRP is never substituted for district GRP.
- `data/district_names.json` — official SIAT classifier names (Uzbek
  Latin/Cyrillic, Russian, English) and region membership for all 206
  districts; Karakalpak names pending a verified source.
- `data/indicator_registry.json` — one record per indicator: theme, tier,
  spatial-support class, unit, polarity, source, coverage, update path,
  five-language labels.
- `docs/DATA_POLICY.md` — reuse terms and publication policy.
- `docs/GAPS.md` — documented gaps register.
- `docs/ROADMAP.md` — development phases 1.0–15.0 and guardrails.
- `PROJECT_PROGRESS.md` — current status.

District boundaries are derived from mahalla contours (pdlpad/SOATO, CC BY 4.0),
merged and simplified; they are research boundaries, not official ones.
Boundary/area files are built during deployment, not committed.

## Run locally

Static site, no build step for the pages themselves:

```sh
python3 -m http.server 8000
# open http://localhost:8000/
```

Note: `data/district_area.json` and `data/district_maps.geojson` are generated
in the deployment workflow, so territory/density cards and the map layer need
those build outputs locally.

## Checks

```sh
python3 scripts/check_site.py
```

Validates the indicator registry against the dictionary/panel, translation-row
completeness, internal links, duplicate element IDs and CSV headers.

## Licence and attribution

Official aggregate SIAT/stat.uz statistics are reused with attribution under
the official dissemination policy (see `docs/DATA_POLICY.md`). Weather and
air-quality values: Open-Meteo. Map tiles: OpenStreetMap contributors.
Boundaries: pdlpad/SOATO (CC BY 4.0).
