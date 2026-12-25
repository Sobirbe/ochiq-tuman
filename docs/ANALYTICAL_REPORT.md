# Analytical report

Socio-economic analytical report for any chosen district (region and
national variants reuse the same Territory/Report-year selectors),
generated in the browser from the same published data as the profile.
Open it with the **Analytical report** button beside Report (PDF), or by
deep link: `?soato=<code>&report=analytical` (optional `level=region|national`
and `year=YYYY`). Print / Save as PDF uses the same print stylesheet;
the report flows over as many A4 pages as it needs.

## Scope

This report is socio-economic only. Environment appears solely as two
headline indicators — PM2.5 (population-weighted, ACAG model) and summer
land-surface temperature (population-weighted satellite estimate, not air
temperature) — crosslinked to
[Ochiq EcoAtlas](https://sobirbe.github.io/ochiq-ecoatlas/), where detailed
ecology lives. There is no ecological analysis section here; the site
checker fails if ecological indicators enter the analytical block.
Housing utilities (water, sewage, gas, hot water, heating) are housing
services and stay. The composite's environment domain is shown only as a
composite component, labelled as such.

## Structure

Core argument first (overall judgement / strengths / pressures /
priorities, each bullet carrying its evidence number and a link to the
detailed section), then detailed analysis: people → economy & work →
housing & services → health → budget context → composite/peers/region
position (real-boundary locator and region composite choropleth) →
trends & watchlist → evidence-based priorities → environment headline →
methods and an evidence table (indicator, year, value, source file,
geography). Charts are generated per language from the same data.

## Narrative rules

- Every number carries its year and geography (district / district grid /
  regional or national context) and keys to an evidence-table row.
  Latest value at or before the selected year, actual year labelled.
- Missing is missing, never zero. Regional/national values are labelled
  context, never copied onto a district; no district budget or GRP is
  invented (the budget section is regional context only, stated
  explicitly).
- Nominal money is labelled current prices and never called real growth.
  Associations are not causes; priorities start with a diagnostic step
  and name the data that would confirm or refute them.
- The composite is shown with its domains, equal 25% weights and rank
  sensitivity range, and never replaces the indicators. It is computed
  for 2025 only and is omitted for earlier selected years.
- Population projections are a trend model with a band, not
  cohort-component and not an observation.
- Sharp year-on-year jumps (≥30% since 2020) are flagged on the
  watchlist for verification, not interpreted as change.
- Arithmetic gaps (e.g. doctors to the peer median) are labelled
  arithmetic, not plans. Boundaries are candidate geometry
  (OpenStreetMap-based), not official; district codes are internal keys
  and are not shown to readers.

## Languages

Uzbek Latin (latest ÖĞŞÇ spelling, law ZRU-1184), Uzbek Cyrillic,
Karakalpak, Russian and English, from one keyed template; numbers are
locale-formatted. Karakalpak district names fall back to Uzbek Latin
until sourced, never invented; native review is pending, Karakalpak
especially.
