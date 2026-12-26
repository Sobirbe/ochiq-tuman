# Population forecast validation (Ochiq Tuman 2.0, Phase 9)

Rolling-origin backtests of four transparent trend methods on the
SIAT district population panel (2010–2026), national and district
level. Reproduce with `python3 scripts/build_forecast_validation.py`;
full numbers (MAE/RMSE/MAPE/median APE/bias, interval coverage and
width, per-origin and per-district detail) in
`data/forecast_validation.json`.

## Design

- **Origins** 2015–2025, **horizons** 1/3/5 years (target ≤ 2026),
  plus 10 years from origin 2016. Expanding training window from
  2010; a district with an administrative break
  (`data/admin_crosswalk.json`) trains from its last break year and
  break-year growth intervals are excluded.
- **Methods:** naive (flat), growth (mean annual log growth),
  log-linear (OLS of log population on year), damped (log-linear
  slope, increments damped by φ = 0.85 per year, fixed a priori).
- **District eligibility:** observed at origin and target, ≥5
  training years, no break inside the forecast window. Exclusions
  are counted per origin/horizon in the JSON and never imputed;
  all methods are scored on the same eligible set
  (district n: 1y 2094, 3y 1665, 5y 1265, 10y 180
  district-origin pairs; national n: 11/9/7/1).
- **National series:** sum of district values present each year
  (193 districts in 2010 → 206 from 2023 as districts split;
  predecessor units cover the territory). It is not an independently
  published national series.
- **Intervals:** log forecast ± z·σ·√horizon, σ from in-sample
  one-step residuals of the same method. Approximate by
  construction (in-sample σ, overlapping origins).

## Results: MAPE % (bias % in brackets)

District level (pooled over origins):

| Method | 1 year | 3 years | 5 years | 10 years |
|---|---|---|---|---|
| naive | 1.81 (-1.79) | 5.32 (-5.29) | 8.68 (-8.67) | 16.39 (-16.39) |
| growth | 0.32 (-0.15) | 0.94 (-0.56) | 1.61 (-1.03) | 3.07 (-1.95) |
| log_linear | 0.70 (-0.45) | 1.23 (-0.78) | 1.84 (-1.17) | 3.33 (-2.25) |
| damped | 0.47 (-0.41) | 1.98 (-1.87) | 4.02 (-3.94) | 10.20 (-10.20) |

National level:

| Method | 1 year | 3 years | 5 years | 10 years |
|---|---|---|---|---|
| naive | 1.88 (-1.88) | 5.59 (-5.59) | 9.20 (-9.20) | 17.41 (-17.41) |
| growth | 0.21 (-0.20) | 0.72 (-0.72) | 1.36 (-1.36) | 2.74 (-2.74) |
| log_linear | 0.58 (-0.58) | 1.01 (-1.01) | 1.56 (-1.56) | 3.03 (-3.03) |
| damped | 0.46 (-0.46) | 2.08 (-2.08) | 4.34 (-4.34) | 11.09 (-11.09) |

Population-weighted district MAPE (growth method):
0.31% (1y), 0.93% (3y),
1.61% (5y) — large districts are not
systematically easier or harder than the unweighted average unless
these differ materially from the table above.

Interval coverage, % of actuals inside 80% / 95% intervals,
district level:

| Method | 1 year | 3 years | 5 years | 10 years |
|---|---|---|---|---|
| naive | 4 / 7 | 1 / 3 | 0 / 2 | 1 / 1 |
| growth | 63 / 82 | 41 / 58 | 29 / 45 | 18 / 32 |
| log_linear | 37 / 56 | 34 / 52 | 27 / 41 | 16 / 25 |
| damped | 46 / 64 | 9 / 16 | 2 / 6 | 1 / 2 |

National level:

| Method | 1 year | 3 years | 5 years | 10 years |
|---|---|---|---|---|
| naive | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| growth | 36 / 64 | 11 / 11 | 0 / 0 | 0 / 0 |
| log_linear | 9 / 27 | 0 / 0 | 0 / 0 | 0 / 0 |
| damped | 18 / 36 | 0 / 0 | 0 / 0 | 0 / 0 |

Damped-φ sensitivity (pooled 1/3/5-year MAPE %):

| φ | District | National |
|---|---|---|
| 0.7 | 2.75 | 2.96 |
| 0.85 | 1.87 | 2.01 |
| 0.95 | 1.15 | 1.18 |

Largest district growth-method errors at horizon 5 (all origins):

| District | Origin→target | Error |
|---|---|---|
| Yaşnobod tumani | 2019→2024 | -14.9% |
| Yaşnobod tumani | 2018→2023 | -14.2% |
| Bektemir tumani | 2021→2026 | -13.7% |
| Yaşnobod tumani | 2017→2022 | -13.2% |
| Yaşnobod tumani | 2020→2025 | -13.2% |

## Caveats

- **Register, not census.** The panel is administrative/
  register-based population estimates published via SIAT, not
  census counts. Backtest "actuals" are later vintages of the same
  administrative series, so this validates trend extrapolation
  against the register, not against a census benchmark. The
  preliminary 2026 census total (over 39 million, IMRS Atlas p. 53;
  `docs/IMRS_CONTEXT.md`) is a different measurement, is not used
  as a target here, and a census-based revision would shift levels
  and could change measured errors. District census results, when
  published, should trigger a re-validation against census levels
  before any projection is re-based.
- **Boundaries.** Administrative changes are handled by exclusion
  and retraining, never splicing. Recently formed districts have
  short or no backtest history, so district results describe
  established districts best; the excluded counts are in the JSON.
- **Correlated errors.** Overlapping rolling origins share training
  and target years; pooled metrics average correlated errors, not
  independent samples. No significance tests are claimed, and
  small MAPE differences between methods should not be over-read.
- **What trend methods cannot do.** None of the four anticipates
  fertility/mortality/migration regime change, policy shocks or
  future boundary changes. Negative bias at longer horizons (see
  tables) is the signature of growth accelerating relative to the
  training window — or of register coverage improving — and is a
  reason the published projections shrink district growth toward
  regional/national rates rather than extrapolating it raw.
- **Relation to published projections.** `docs/PROJECTIONS.md`
  uses a shrinkage estimator, not any method validated here; its
  own backtests are in `data/population_projections.json`
  (e.g. 2021→2026 MAPE 1.67%). This phase benchmarks the simple
  alternatives that estimator must beat, on a wider origin set.
- **Intervals** use in-sample σ and √horizon scaling; coverage
  below nominal at longer horizons means growth drift dominates
  year-to-year noise, and published bands should be read as
  scenarios, not confidence intervals.
