# District benchmarking (Phase 10.2)

Every district indicator on the profile carries context: rank
among districts observed in the same year (1 = highest),
percentile, region average, national average, index to the
national average (= 100) and the median of a peer group of
similar districts. The headline population card shows its rank.
Missing stays missing: a district with no value gets no rank,
and ranks are computed only among observed values, so `n` can
be below 206 for discontinued or newly formed series.

## Averages

- Rates, shares and per-capita indicators: **population-
  weighted** region/national averages (same-year population).
- Average wage: **employment-weighted** (same-year employed).
- Counts and totals (population, hospitals, industry output…):
  **simple district mean**, labelled as an average district,
  not a per-capita figure.
- The simple mean is published next to the weighted average in
  `data/benchmarking.csv` for every indicator, so the choice is
  auditable. Per-indicator method: `weight_method` column and
  `data/benchmarking.json`.
- Index = 100 × value / national average, only where the
  average is positive and the value non-negative (never for
  net migration). Nominal indicators are compared within one
  year only; the index is scale-free.

## Rank, percentile, polarity

Rank 1 is always the **highest** value (competition ranking;
ties share a rank). Percentile is the scaled mid-rank
`100 × (below + 0.5 × (ties − 1)) / (n − 1)` among the `n`
observed districts: the lowest observed value scores 0, the
highest 100, ties split the middle. It is not the simple
share of districts below. For `higher_worse` indicators
(unemployment, disease incidence) the profile line adds
"higher = worse" in all five languages so rank 1 is not read
as best.

## Peer groups

Fixed from 2026 population and SOATO unit type; full
membership in `data/benchmarking.json`:

| Group | Districts |
|---|---|
| cities (`city`) | 31 |
| Tashkent city districts (`tashkent_districts`) | 12 |
| large districts (≥200k) (`district_large`) | 67 |
| medium districts (100–200k) (`district_medium`) | 61 |
| small districts (<100k) (`district_small`) | 35 |

City units are SOATO type digit 4; Tashkent city districts
are separated because they are urban districts of a capital,
not comparable with rural districts of similar population.
Peer figure shown is the **median** of observed peer values in
the same year (robust to capital-city outliers).

## Data

`data/benchmarking.csv`: 11100 records — every panel
indicator × district at its latest observed year, with value,
rank, n, percentile, region/national averages and simple
means, index, peer group/n/median, weight method and polarity.
`data/benchmarking.json`: method summary, peer membership,
per-indicator weight/polarity/latest year. The profile
recomputes the same figures client-side from the panel;
`scripts/check_site.py` recomputes the CSV independently.

## Example (Nukus city, latest year per indicator)

| Indicator | Year | Value | Rank | Percentile | Region avg | National avg | Index | Peer median |
|---|---|---|---|---|---|---|---|---|
| population | 2026 | 356,100.00 | 13/206 | 94 | 126,417.65 | 189,434.95 | 188 | 165,900.00 |
| unemployment | 2025 | 4.60 | 139/206 | 30 | 4.96 | 4.78 | 96 | 4.30 |
| wage | 2025 | 5,869,638.00 | 20/206 | 91 | 3,960,678.87 | 4,201,103.33 | 140 | 5,008,872.00 |
| doctors_rate | 2025 | 63.20 | 18/206 | 92 | 27.36 | 29.07 | 217 | 39.60 |

## Limitations

- Benchmarks describe position, not performance: a high
  doctors-per-10,000 rank may reflect a regional hospital
  serving neighbouring districts.
- Peer groups use size and unit type only; they do not
  control for geography, economy or age structure.
- Latest years differ by indicator (e.g. housing stock
  ends 2018); the year is always shown next to the value.
