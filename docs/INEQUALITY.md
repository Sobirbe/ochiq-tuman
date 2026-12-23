# Regional inequality analysis (Phase 10.1)

Implemented locally 2026-12-23, stacked on Phase 10.0, not merged/live.

**District inequality is not household inequality.** Everything here
measures disparities *between districts* (their averages or totals).
It says nothing about inequality between households or people within
a district, and must not be cited as if it did. The UI states this in
all five languages next to the table.

## Indicators and data

Computed only from already-published district data: the SIAT panel
plus Phase 7.1 district sewage/gas shares
(`data/environment_official.csv`). `industry_pc` is derived here as
industrial production (billion UZS, current prices) × 10⁶ / panel
population = thousand UZS per capita, current prices. Indicators:
population, wage, retail_pc, services_pc, industry_pc, investment_fixed_assets_pc, doctors_rate, beds_rate, water_share, sewage_share, gas_share, unemployment, enterprises_rate. Nominal series (wage, retail and
services per capita, industry and investment per capita) enter only
as within-year ratios, which are scale-free; no deflator is applied
and none is needed for a single year's Gini/CV/p90-p10. Years with
fewer than 50 districts are not computed (none occur for these
series in their published ranges).

## Formulas

For district values xᵢ with population weights wᵢ (same-year panel
population), W = Σwᵢ, μ = Σwᵢxᵢ/W:

- **Gini (weighted):** districts sorted by x; with cumulative weight
  Cᵢ, G = Σ wᵢxᵢ(2Cᵢ − wᵢ)/(W·Σwᵢxᵢ) − 1. Unweighted sets wᵢ = 1.
- **CV:** √(Σwᵢ(xᵢ−μ)²/W)/μ (population, not sample, variance).
- **p90/p10, max/min:** unweighted district quantiles (linear
  interpolation) and extremes, with the extreme districts named in
  the data file. Ratios are null (never infinite) when the
  denominator is zero — e.g. sewage/gas shares of 0% in some
  districts.
- **Top-decile share:** share of the unweighted district total held
  by the top ⌈n/10⌉ districts (concentration).
- **Theil T (weighted):** Σ (wᵢ/W)(xᵢ/μ)ln(xᵢ/μ), zero terms by
  continuity. Decomposition by region r: between =
  Σ (Wᵣ/W)(μᵣ/μ)ln(μᵣ/μ); within = Σ (Wᵣ/W)(μᵣ/μ)Tᵣ;
  between + within = T (checker-verified). The between share is the
  fraction of district inequality that is *between regions* rather
  than between districts of the same region.

## Latest-year national picture (ranked by weighted Gini)

| Indicator | Year | Districts | Gini (w) | CV (w) | p90/p10 | Top-decile share % | Between-region Theil % |
|---|---|---|---|---|---|---|---|
| industry_pc | 2025 | 206 | 0.620089 | 2.875369 | 10.824532 | 62.619 | 39.052 |
| services_pc | 2025 | 206 | 0.574821 | 1.685884 | 5.470576 | 50.906 | 76.665 |
| investment_fixed_assets_pc | 2025 | 206 | 0.445649 | 0.999719 | 9.533296 | 39.38 | 33.928 |
| retail_pc | 2025 | 206 | 0.41852 | 0.933143 | 5.277682 | 34.282 | 54.164 |
| doctors_rate | 2025 | 206 | 0.416105 | 1.002561 | 4.268908 | 36.744 | 26.839 |
| beds_rate | 2025 | 206 | 0.402884 | 0.88748 | 4.390582 | 34.186 | 10.384 |
| gas_share | 2025 | 206 | 0.335303 | 0.586645 | 6.115265 | 18.18 | 48.246 |
| enterprises_rate | 2026 | 206 | 0.328271 | 0.722136 | 3.547619 | 26.729 | 60.94 |
| sewage_share | 2025 | 206 | 0.284409 | 0.518417 | 3.716828 | 20.805 | 47.065 |
| population | 2026 | 206 | 0.262829 | 0.502226 | 5.642984 | 22.106 | 26.42 |
| wage | 2025 | 206 | 0.184515 | 0.407736 | 1.946284 | 20.235 | 56.097 |
| water_share | 2025 | 206 | 0.131408 | 0.23902 | 1.955224 | 13.052 | 25.964 |
| unemployment | 2025 | 206 | 0.059491 | 0.105922 | 1.317073 | 11.755 | 28.586 |

## Convergence

Sigma-convergence: OLS slope of the weighted Gini (and CV, in the
data file) on year. Beta-convergence: OLS of annualised log growth
between the first and latest year on log initial level; headline
estimate excludes districts with an administrative break in the
window (`data/admin_crosswalk.json`), sensitivity includes them.
A negative beta slope means initially-low districts grew faster —
necessary, not sufficient, for falling dispersion (regression to
the mean and measurement error also produce it). For nominal series
a common price change shifts the intercept only; regional price
differences are not controlled, so nominal beta slopes are
descriptive, not real convergence speeds. Implied speed
−ln(1+βT)/T is in the data file where defined.

| Indicator | Window | Gini (w) first → latest | Sigma slope/yr | Beta slope (t), excl. breaks | n | Beta incl. breaks |
|---|---|---|---|---|---|---|
| population | 2010–2026 | 0.268977 → 0.262829 | -0.000552 | 0.001703 (2.955) | 180 | -0.001326 |
| wage | 2017–2025 | 0.136242 → 0.184515 | 0.006674 | 0.000141 (0.019) | 180 | 0.000724 |
| retail_pc | 2010–2025 | 0.451316 → 0.41852 | -0.00263 | -0.017954 (-6.722) | 180 | -0.018147 |
| services_pc | 2020–2025 | 0.537836 → 0.574821 | 0.009627 | 0.004818 (1.404) | 199 | 0.00302 |
| industry_pc | 2010–2025 | 0.696588 → 0.620089 | -0.005133 | -0.030987 (-12.775) | 180 | -0.030426 |
| investment_fixed_assets_pc | 2010–2025 | 0.557995 → 0.445649 | -0.005644 | -0.034908 (-9.951) | 181 | -0.034365 |
| doctors_rate | 2010–2025 | 0.364228 → 0.416105 | 0.010947 | -0.006692 (-2.366) | 180 | -0.007725 |
| beds_rate | 2010–2025 | 0.332309 → 0.402884 | 0.011933 | -0.00294 (-0.779) | 179 | -0.002178 |
| water_share | 2010–2025 | 0.10932 → 0.131408 | 0.004984 | -0.028881 (-4.993) | 180 | -0.028413 |
| sewage_share | 2016–2025 | 0.520331 → 0.284409 | -0.032475 | -0.089419 (-38.012) | 177 | -0.089631 |
| gas_share | 2010–2025 | 0.120681 → 0.335303 | 0.018552 | 0.038723 (3.186) | 178 | 0.046538 |
| unemployment | 2010–2025 | 0.16166 → 0.059491 | -0.008306 | -0.054879 (-33.453) | 180 | -0.056082 |
| enterprises_rate | 2010–2026 | 0.319565 → 0.328271 | 0.000782 | -0.005737 (-2.136) | 180 | -0.008889 |

## Limitations

- Between-district only; within-district (household) inequality is
  invisible here and typically larger.
- District boundaries change (Phase 8.1 crosswalk); long-window
  comparisons for break districts are flagged/excluded, not spliced.
- Shares bounded at 0–100% (water/sewage/gas, unemployment) have
  mechanically compressed Gini as coverage saturates; read p90/p10
  and the level alongside.
- Wage covers formal-sector average monthly wage as published;
  retail/services per capita reflect where turnover is recorded,
  not only where consumers live (Tashkent-city effect).
- Population "inequality" is concentration of people across
  administrative units, not welfare.

## Files

- `scripts/build_inequality.py` — reproducible build (this doc's
  tables are generated by it).
- `data/inequality.csv` — every indicator × year × geography
  (national + 14 regions) with all metrics and named extremes.
- `data/inequality.json` — latest-year summary, national series and
  convergence results; embedded in `index.html` (Region sector
  table: selected district's region vs country, wage-Gini trend
  chart), checker-verified. For the files to deploy as files, Sobir
  adds `data/inequality.csv data/inequality.json` to the Pages
  workflow copy line; the embedded copy works meanwhile.
