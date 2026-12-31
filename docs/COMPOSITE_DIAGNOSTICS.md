# Composite diagnostics (Ochiq Tuman 2.0, Phase 8)

Diagnostics of the published composite development index
(`docs/COMPOSITE.md`): 17 components, 4 domains, equal domain weights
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
2 districts with 14/17, 1 districts with 16/17, 203 districts with 17/17.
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
| economy_work | 1.000 | 0.443 | 0.623 | -0.320 |
| health | 0.443 | 1.000 | 0.389 | -0.098 |
| housing_utilities | 0.623 | 0.389 | 1.000 | -0.150 |
| environment | -0.320 | -0.098 | -0.150 | 1.000 |

2 of 136 component pairs reach
|Spearman| ≥ 0.70:

| Component A | Component B | Same domain | Spearman | Pearson | n |
|---|---|---|---|---|---|
| sewage_share | hot_water_share | yes | 0.852 | 0.852 | 206 |
| hot_water_share | heating_share | yes | 0.748 | 0.747 | 205 |

Eigenvalues of the component Spearman matrix
(203 listwise-complete districts): the first
component carries 39.2% of the
variance and the effective number of components is
5.3 of 17 — the components
overlap substantially, as expected for development indicators, but
are far from one-dimensional. This is descriptive only: the index is
formative (components define the concept), so internal consistency
is not a validity requirement and no Cronbach alpha is reported.
Per-component mean |Spearman| (within/between domains), strongest
partner and correlation with the composite are in the JSON
(`redundancy.per_component`, `correlations`).

## Weighting scenarios

The seven scenarios behind the published rank ranges, each against the
equal-domain-weight baseline. "Moving" is an absolute rank change; decile
retention is the share of the baseline top (bottom) tenth that stays there.
Per-district ranks: `data/composite_sensitivity.csv`.

| Scenario | n | Spearman | Kendall τ-b | Median / max change | ≥5 | ≥10 | ≥20 | Top decile kept | Bottom decile kept |
|---|---|---|---|---|---|---|---|---|---|
| equal_indicator | 206 | 0.992 | 0.926 | 5 / 23 | 51.0% | 22.8% | 1.0% | 86% | 95% |
| economy_heavy | 206 | 0.982 | 0.889 | 6 / 38 | 64.1% | 35.0% | 11.2% | 86% | 90% |
| environment_heavy | 206 | 0.961 | 0.831 | 11 / 53 | 76.7% | 56.3% | 25.2% | 57% | 81% |
| without_economy_work | 204 | 0.928 | 0.765 | 15 / 70 | 78.9% | 64.7% | 37.3% | 57% | 81% |
| without_health | 204 | 0.955 | 0.819 | 10 / 54 | 71.6% | 52.5% | 26.5% | 81% | 67% |
| without_housing_utilities | 204 | 0.924 | 0.764 | 14 / 64 | 80.4% | 63.2% | 35.3% | 67% | 71% |
| without_environment | 206 | 0.951 | 0.806 | 12 / 54 | 77.7% | 56.3% | 27.2% | 76% | 81% |

A range between scenario ranks is not a confidence interval: it reflects
weighting choices only, not measurement error or change over time.

## Leave-one-out

Dropping each indicator in turn (domain recomputed from the
remaining components under the published ≥half rule; composite
threshold ≥13 of 17), ordered by rank correlation with the baseline:

| Dropped indicator | Domain | Spearman vs baseline | Mean |Δrank| | Max |Δrank| | Moving >10 |
|---|---|---|---|---|---|
| vegetation_fraction_sentinel | environment | 0.9647 | 11.9 | 46 | 92 |
| pm25_exposure_population_weighted | environment | 0.9649 | 11.6 | 49 | 88 |
| vegetation_change | environment | 0.9790 | 9.4 | 42 | 72 |
| incidence_viral_hepatitis | health | 0.9850 | 8.0 | 36 | 57 |
| incidence_acute_intestinal | health | 0.9892 | 6.8 | 31 | 43 |
| beds_rate | health | 0.9894 | 6.7 | 25 | 45 |
| doctors_rate | health | 0.9905 | 6.0 | 28 | 34 |
| water_share | housing_utilities | 0.9926 | 5.3 | 24 | 31 |
| wage | economy_work | 0.9927 | 5.1 | 26 | 27 |
| enterprises_rate | economy_work | 0.9944 | 4.2 | 22 | 19 |
| unemployment | economy_work | 0.9946 | 4.4 | 20 | 14 |
| gas_share | housing_utilities | 0.9948 | 4.2 | 21 | 23 |
| retail_pc | economy_work | 0.9956 | 4.1 | 18 | 12 |
| heating_share | housing_utilities | 0.9964 | 3.5 | 21 | 8 |
| services_pc | economy_work | 0.9966 | 3.5 | 18 | 11 |
| sewage_share | housing_utilities | 0.9972 | 3.3 | 14 | 7 |
| hot_water_share | housing_utilities | 0.9972 | 3.2 | 14 | 6 |

Dropping each domain in turn (remaining domains renormalised to
equal thirds; districts left with fewer than 3 domains are unscored,
which is why dropping a domain other than Environment unscored the
two Namangan units). These replicate the published
`without_*` sensitivity scenarios exactly (checked in the JSON):

| Dropped domain | n scored | Spearman vs baseline | Mean |Δrank| | Max |Δrank| | Moving >10 |
|---|---|---|---|---|---|
| housing_utilities | 204 | 0.9236 | 17.9 | 64 | 123 |
| economy_work | 204 | 0.9278 | 17.6 | 70 | 127 |
| environment | 206 | 0.9506 | 14.5 | 54 | 112 |
| health | 204 | 0.9547 | 13.4 | 54 | 102 |

## Monte Carlo weight uncertainty

Domain weights drawn from Dirichlet(8, 8, 8, 8) — mean 0.25, sd
≈0.074 per weight — 10,000 draws, seed 20261226, renormalised
over present domains. A second scenario also perturbs within-domain
component weights (Dirichlet(10 each)). Per-district rank medians,
5–95% and 2.5–97.5% intervals, IQRs, top-10/top-quartile/
bottom-quartile probabilities and score intervals are in the JSON
(`monte_carlo`).

Domain-weights-only: median 90% rank-interval width
32 places;
9%
of districts have width ≤10,
29%
≤20, and
14%
wider than 50. Adding component-weight perturbation widens the
median interval to
43 places.
Widest intervals (domain weights only) — districts whose domain
profile is most uneven, so their rank is most weight-dependent:

| District | Baseline rank | 5–95% rank interval | Width |
|---|---|---|---|
| Bekobod tumani | 129 | 90–171 | 81 |
| Guliston tumani | 146 | 102–181 | 79 |
| Toşkent tumani | 102 | 70–144 | 74 |
| Quyiçirçiq tumani | 100 | 70–142 | 72 |
| Sayxunobod tumani | 128 | 92–163 | 71 |

These intervals cover weight uncertainty only. They do not include
measurement error in the components (modelled PM2.5/vegetation,
supply-side health counts, tied values in some components —
see `docs/COMPOSITE.md` caveats), so true rank uncertainty is wider.
The Namangan units' intervals also inherit the renormalisation
artefact noted in `docs/COMPOSITE.md`.

## Peer-group and region ranks

Peer groups are the Phase 10.2 groups (unit type + 2026 population
size; `docs/BENCHMARKING.md`). Composite distribution by peer group:

| Peer group | n | Median score | IQR |
|---|---|---|---|
| city | 31 | 66.9 | 63.1–69.1 |
| tashkent_districts | 12 | 71.1 | 67.0–72.2 |
| district_large | 67 | 40.7 | 35.8–46.2 |
| district_medium | 61 | 45.9 | 40.0–52.6 |
| district_small | 35 | 50.3 | 45.0–56.7 |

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
