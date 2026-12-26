# Statistical audit — observation and aggregation rules

## Critical finding fixed in v1.2.3 (artificial 2026 points)

The analytical territory report plotted wage and unemployment by
*requested* year using latest-at-or-before values (`atYear` via
`anaVal`/`anaAgg`). Population is observed for all 206 districts in
2026, but wage and unemployment end in 2025 (exact-year coverage
2026: 0/206 for both, 206/206 for population). The chart therefore
drew a 2026 point that was the 2025 value re-weighted by 2026
population — an observation that does not exist.

Rules now enforced in `index.html` and guarded by
`scripts/check_site.py` + `scripts/test_analytical_observations.mjs`:

- Historical series and chart points use exact-year observations only
  (`getExactObservation`, `getHistoricalSeries`, `anaAgg(...,
  exactOnly=true)`, `anaPopSum(..., exactOnly=true)`). A year with no
  observation is not plotted; nothing is carried forward.
- Summary figures use the latest available observation
  (`getLatestAvailableObservation`, `getComparableObservations`) and
  are labelled with its actual year.
- Aggregates are computed over a common observation year
  (`getCommonObservationYear`): the requested year when it has data,
  otherwise the latest earlier year with at least half the districts
  reporting. Coverage (districts reporting / districts in territory)
  is returned by `getObservationCoverage` and shown in report tables.
- Aggregation weights match the indicator (Phase 2): wage weighted by
  employed, unemployment by labour force derived in the same exact
  year (`employed / (1 - u/100)`), per-capita/per-1,000/per-10,000
  rates and population shares weighted by population. Weights always
  come from the observation year, never a later year.
- National reports never compare the country with itself (Phase 3):
  no National = 100 column, chart, KPI or duplicate domain marks.

## Known remaining inconsistencies

- `data/benchmarking.json` still records `weight_method: population`
  for unemployment, so profile benchmark averages (`bench()`, already
  exact-year) differ slightly from analytical-report aggregates.
  Aligning it is a data rebuild, not a code-only change.
- Early years have partial district coverage (193/206 in 2010, rising
  to 206/206 in 2023) because districts were formed later; territory
  sums/means for those years cover reporting districts only and the
  coverage column says so.
- Wage is nominal, current prices; growth is never described as real.
- Population projections are a trend model, plotted dashed and
  separate from observations; never spliced into the panel.
