# Composite diagnostics (Ochiq Tuman 2.0, Phase 8)

Diagnostics of the published composite development index
(`docs/COMPOSITE.md`): 18 components, 4 domains, equal domain weights
(25% each), mid-rank percentile scores, no imputation. This phase
changes nothing in the index; it measures how much the published
ranks depend on component overlap, on any single component or
domain, and on the equal-weight choice. Reproduce with
`python3 scripts/build_composite_diagnostics.py`; full numbers in
`data/composite_diagnostics.json`.

Baseline check: recomputing the composite from `data/composite.csv`
reproduces every published rank exactly (max score difference
0.0001, CSV rounding).

## Coverage

206 of 206 districts
are scored. Components present per district:
2 districts with 15/18, 1 districts with 17/18, 203 districts with 18/18.
The shortfall is the two Namangan units (no Environment domain: the
combined PM2.5/satellite group is not split or duplicated) and one
district missing heating share. Per-component and per-domain missing
lists are in the JSON (`coverage`).

## Correlations and redundancy

Correlations are pairwise-complete on the polarity-adjusted
percentile scores that are actually aggregated (positive = districts
scoring well on one component tend to score well on the other);
Pearson and Spearman matrices, raw-value matrices, and n for every
pair are in the JSON. Domain–domain Spearman correlations:

| Domain | economy_work | health | housing_utilities | environment |
|---|---|---|---|---|
| economy_work | 1.000 | 0.359 | 0.623 | -0.320 |
| health | 0.359 | 1.000 | 0.266 | -0.076 |
| housing_utilities | 0.623 | 0.266 | 1.000 | -0.150 |
| environment | -0.320 | -0.076 | -0.150 | 1.000 |

2 of 153 component pairs reach
|Spearman| ≥ 0.70:

| Component A | Component B | Same domain | Spearman | Pearson | n |
|---|---|---|---|---|---|
| sewage_share | hot_water_share | yes | 0.852 | 0.852 | 206 |
| hot_water_share | heating_share | yes | 0.748 | 0.747 | 205 |

Eigenvalues of the component Spearman matrix
(203 listwise-complete districts): the first
component carries 37.2% of the
variance and the effective number of components is
5.8 of 18 — the components
overlap substantially, as expected for development indicators, but
are far from one-dimensional. This is descriptive only: the index is
formative (components define the concept), so internal consistency
is not a validity requirement and no Cronbach alpha is reported.
Per-component mean |Spearman| (within/between domains), strongest
partner and correlation with the composite are in the JSON
(`redundancy.per_component`, `correlations`).

## Leave-one-out

Dropping each indicator in turn (domain recomputed from the
remaining components under the published ≥half rule; composite
threshold ≥13 of 17), ordered by rank correlation with the baseline:

| Dropped indicator | Domain | Spearman vs baseline | Mean |Δrank| | Max |Δrank| | Moving >10 |
|---|---|---|---|---|---|
| pm25_exposure_population_weighted | environment | 0.9612 | 12.4 | 48 | 95 |
| vegetation_fraction_sentinel | environment | 0.9625 | 12.4 | 43 | 97 |
| vegetation_change | environment | 0.9760 | 9.9 | 46 | 77 |
| incidence_viral_hepatitis | health | 0.9900 | 6.5 | 27 | 44 |
| beds_rate | health | 0.9915 | 5.9 | 22 | 42 |
| water_share | housing_utilities | 0.9925 | 5.4 | 21 | 32 |
| wage | economy_work | 0.9930 | 5.0 | 23 | 30 |
| vaccination_measles | health | 0.9930 | 5.6 | 22 | 25 |
| incidence_acute_intestinal | health | 0.9931 | 5.4 | 26 | 27 |
| enterprises_rate | economy_work | 0.9932 | 4.7 | 25 | 26 |
| doctors_rate | health | 0.9933 | 5.1 | 23 | 25 |
| gas_share | housing_utilities | 0.9941 | 4.6 | 24 | 24 |
| unemployment | economy_work | 0.9948 | 4.4 | 20 | 22 |
| retail_pc | economy_work | 0.9949 | 4.6 | 16 | 21 |
| heating_share | housing_utilities | 0.9959 | 3.7 | 26 | 14 |
| services_pc | economy_work | 0.9963 | 3.7 | 15 | 13 |
| sewage_share | housing_utilities | 0.9971 | 3.4 | 18 | 5 |
| hot_water_share | housing_utilities | 0.9974 | 3.1 | 15 | 8 |

Dropping each domain in turn (remaining domains renormalised to
equal thirds; districts left with fewer than 3 domains are unscored,
which is why dropping a domain other than Environment unscored the
two Namangan units). These replicate the published
`without_*` sensitivity scenarios exactly (checked in the JSON):

| Dropped domain | n scored | Spearman vs baseline | Mean |Δrank| | Max |Δrank| | Moving >10 |
|---|---|---|---|---|---|
| housing_utilities | 204 | 0.9085 | 19.8 | 67 | 127 |
| economy_work | 204 | 0.9189 | 18.9 | 72 | 135 |
| environment | 206 | 0.9463 | 15.2 | 59 | 112 |
| health | 204 | 0.9563 | 13.4 | 63 | 97 |

## Monte Carlo weight uncertainty

Domain weights drawn from Dirichlet(8, 8, 8, 8) — mean 0.25, sd
≈0.074 per weight — 10,000 draws, seed 20261226, renormalised
over present domains. A second scenario also perturbs within-domain
component weights (Dirichlet(10 each)). Per-district rank medians,
5–95% and 2.5–97.5% intervals, IQRs, top-10/top-quartile/
bottom-quartile probabilities and score intervals are in the JSON
(`monte_carlo`).

Domain-weights-only: median 90% rank-interval width
33 places;
8%
of districts have width ≤10,
27%
≤20, and
19%
wider than 50. Adding component-weight perturbation widens the
median interval to
46 places.
Widest intervals (domain weights only) — districts whose domain
profile is most uneven, so their rank is most weight-dependent:

| District | Baseline rank | 5–95% rank interval | Width |
|---|---|---|---|
| Toşkent tumani | 105 | 73–158 | 85 |
| Guliston tumani | 155 | 106–189 | 83 |
| Sayxunobod tumani | 137 | 98–172 | 74 |
| Termiz şahri | 64 | 43–116 | 73 |
| Bekobod tumani | 107 | 78–151 | 73 |

These intervals cover weight uncertainty only. They do not include
measurement error in the components (modelled PM2.5/vegetation,
supply-side health counts, near-ceiling vaccination percentiles —
see `docs/COMPOSITE.md` caveats), so true rank uncertainty is wider.
The Namangan units' intervals also inherit the renormalisation
artefact noted in `docs/COMPOSITE.md`.

## Peer-group and region ranks

Peer groups are the Phase 10.2 groups (unit type + 2026 population
size; `docs/BENCHMARKING.md`). Composite distribution by peer group:

| Peer group | n | Median score | IQR |
|---|---|---|---|
| city | 31 | 65.6 | 61.3–67.9 |
| tashkent_districts | 12 | 70.0 | 66.4–72.0 |
| district_large | 67 | 41.4 | 36.5–46.9 |
| district_medium | 61 | 46.4 | 41.3–51.8 |
| district_small | 35 | 50.1 | 45.6–55.1 |

Per-district peer rank, peer domain ranks, score minus peer median,
and region (SOATO prefix) rank are in the JSON (`districts`). Peer
groups control for size and unit type only — not geography, economy
or age structure — so a peer rank is context, not a performance
verdict.

## Reading the diagnostics

- Ranks are relative positions among 206 districts, not welfare
  levels; neighbouring ranks are rarely meaningfully different, and
  the Monte Carlo intervals are the honest precision statement.
- No single indicator or domain overturns the ranking
  (leave-one-out Spearman correlations above), but the three
  Environment indicators are individually the most influential:
  with only three components in a 25%-weight domain, each carries
  1/12 of the composite against 1/20 elsewhere, and Environment
  correlates negatively with Economy & work, so dropping one moves
  ranks most (mean |Δrank| ≈ 10–12). Correlated components also
  mean some
  underlying conditions are effectively counted more than once;
  the strong-pair table names where.
- Equal domain weights remain a choice, not a finding. The
  diagnostics quantify what that choice costs in rank stability;
  they do not select alternative weights.
