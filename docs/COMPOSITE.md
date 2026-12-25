# Composite development index (Phase 10.3)

Live since PR #14 (2026-12-23).
Reproducible: `python3 scripts/build_composite.py` →
`data/composite.csv` (206 districts, component values + percentiles,
domain scores, scenario ranks) and `data/composite.json` (embedded in
the profile as `COMP`, checker-verified).

**The index is relative position among districts, not welfare.** A
score of 70 means the district sits, on average across components, at
about the 70th percentile of districts — nothing about absolute
living standards, and districts can all improve while scores stay
flat. It never replaces the underlying indicators: every component
value is on the district profile (Overview grouped stats and the
environmental sectors), and the profile composite block lists each
component's percentile alongside the score.

**Weights are confirmed.** Equal domain weights (25% each),
confirmed 2026-12-23; the sensitivity table below shows
how much that choice matters.

## Components (18, published district data only)

Latest common years: panel/official amenities 2025, PM2.5 exposure
2024 (latest published), vegetation summer 2025 and change
2019–20 vs 2024–26. Nominal money components (wage, retail/services
per capita) enter only as within-year positions, so inflation does
not move scores. Excluded deliberately: population size/growth
(scale, not development), births/migration (no unambiguous polarity),
industry/investment/export per capita (single-plant volatility —
see Phase 10.1 Gini 0.620), commissioned facilities (lumpy annual
flows), housing-stock composition (2018, discontinued), pupils
(count, no district denominator), summer LST (28/205 groups missing
the coverage gate), built-up share and climatic water deficit
(ambiguous polarity / geographic destiny).

| Domain | Component | Year | Polarity | Districts | Justification |
|---|---|---|---|---|---|
| economy_work | wage | 2025 | higher better | 206 | formal earnings level (nominal, within-year position only) |
| economy_work | unemployment | 2025 | lower better | 206 | labour-market slack |
| economy_work | retail_pc | 2025 | higher better | 206 | consumer-market activity per capita (nominal) |
| economy_work | services_pc | 2025 | higher better | 206 | market-services activity per capita (nominal) |
| economy_work | enterprises_rate | 2025 | higher better | 206 | business density per 1,000 residents |
| health | doctors_rate | 2025 | higher better | 206 | medical staffing per 10,000 (supply, concentrated in cities) |
| health | beds_rate | 2025 | higher better | 206 | hospital capacity per 10,000 (supply) |
| health | vaccination_measles | 2025 | higher better | 206 | preventive coverage, children under 1 |
| health | incidence_viral_hepatitis | 2025 | lower better | 206 | disease burden per 100,000 |
| health | incidence_acute_intestinal | 2025 | lower better | 206 | water/food-borne disease burden per 100,000 |
| housing_utilities | water_share | 2025 | higher better | 206 | dwellings with water supply |
| housing_utilities | sewage_share | 2025 | higher better | 206 | dwellings with sewerage |
| housing_utilities | gas_share | 2025 | higher better | 206 | dwellings with natural gas |
| housing_utilities | hot_water_share | 2025 | higher better | 206 | dwellings with hot water |
| housing_utilities | heating_share | 2025 | higher better | 205 | dwellings with heating |
| environment | pm25_exposure_population_weighted | 2024 | lower better | 204 | population-weighted PM2.5 exposure (modelled, ACAG) |
| environment | vegetation_fraction_sentinel | summer 2025 | higher better | 204 | vegetation cover share (Sentinel-2, modelled) |
| environment | vegetation_change | 2019-20 vs 2024-26 | higher better | 204 | vegetation cover change (modelled) |

## Method

1. **Normalisation:** scaled mid-rank percentile 0–100 within each
   component, `100 × (below + 0.5 × (ties − 1)) / (n − 1)` among
   observed districts (lowest observed = 0, highest = 100 before
   polarity adjustment; 100 = best observed position after it).
   The same formula as benchmarking (`docs/BENCHMARKING.md`).
   Percentiles, not min–max: retail/services per capita and doctors
   per 10,000 have extreme right tails that would compress every
   other district under min–max; percentiles also need no
   winsorisation choice. Cost: distances are discarded — a district
   twice as good and 1% better can score alike. That is stated, not
   hidden.
2. **Domain score:** mean of available component percentiles,
   requiring at least half the domain's components.
3. **Composite:** weighted mean of domain scores, equal domain
   weights (0.25 each), requiring ≥3 of 4 domains **and** ≥14 of 18
   components (≥75%); weights renormalised over present domains.
   Missing components are never imputed.
4. **Namangan city + Namangan district:** PM2.5 and satellite layers
   exist only for the combined group, which is never split or
   duplicated, so both districts have no Environment domain and are
   scored on three domains (15/18 components), flagged by
   `domains_present=3` in the CSV and shown as missing in the UI.
5. **Rank:** competition ranking, 1 = highest score, among
   206 scored districts.

## Sensitivity to weights

| Scenario | Domain weights | Spearman ρ vs baseline | Scored |
|---|---|---|---|
| equal_indicator | economy_work 0.278, health 0.278, housing_utilities 0.278, environment 0.167 | 0.9923 | 206 |
| economy_heavy | economy_work 0.400, health 0.200, housing_utilities 0.200, environment 0.200 | 0.9802 | 206 |
| environment_heavy | economy_work 0.200, health 0.200, housing_utilities 0.200, environment 0.400 | 0.9559 | 206 |
| without_economy_work | economy_work 0.000, health 0.333, housing_utilities 0.333, environment 0.333 | 0.9189 | 204 |
| without_health | economy_work 0.333, health 0.000, housing_utilities 0.333, environment 0.333 | 0.9563 | 204 |
| without_housing_utilities | economy_work 0.333, health 0.333, housing_utilities 0.000, environment 0.333 | 0.9085 | 204 |
| without_environment | economy_work 0.333, health 0.333, housing_utilities 0.333, environment 0.000 | 0.9463 | 206 |

Per-district rank range across baseline + all scenarios is published
(`rank_min/max_sensitivity`); median width
46 ranks, widest 124 ranks.
Leave-one-domain-out is the harshest test: a district whose rank
collapses without one domain is carried by that domain, and the
domain bars on the profile show which.

## Top 10

| Rank | District | SOATO | Score | Economy | Health | Housing | Environment | Rank range |
|---|---|---|---|---|---|---|---|---|
| 1 | Urganch shahri | 1733401 | 79.79 | 94.0 | 76.6 | 90.8 | 57.7 | 1–2 |
| 2 | Chilonzor tumani | 1726294 | 77.81 | 98.4 | 74.6 | 97.8 | 40.4 | 1–5 |
| 3 | Farg‘ona shahri | 1730401 | 74.10 | 86.8 | 73.5 | 86.6 | 49.4 | 3–9 |
| 4 | Urganch tumani | 1733217 | 72.80 | 59.4 | 78.0 | 65.0 | 88.8 | 1–42 |
| 5 | Mirzo Ulug‘bek tumani | 1726269 | 72.71 | 97.0 | 72.6 | 90.9 | 30.4 | 3–21 |
| 6 | Buxoro shahri | 1706401 | 72.64 | 92.6 | 53.5 | 90.8 | 53.7 | 2–14 |
| 7 | Yunusobod tumani | 1726266 | 72.39 | 97.2 | 70.9 | 91.8 | 29.7 | 4–24 |
| 8 | Yakkasaroy tumani | 1726287 | 71.85 | 98.6 | 68.3 | 92.6 | 27.8 | 5–31 |
| 9 | Olmazor tumani | 1726280 | 71.70 | 90.8 | 68.0 | 96.0 | 32.0 | 6–23 |
| 10 | Zarafshon shahri | 1712408 | 70.91 | 86.6 | 57.1 | 89.1 | 50.9 | 4–19 |

## Bottom 10

| Rank | District | SOATO | Score | Economy | Health | Housing | Environment | Rank range |
|---|---|---|---|---|---|---|---|---|
| 197 | Jarqo‘rg‘on tumani | 1722212 | 31.38 | 39.6 | 23.9 | 28.2 | 33.8 | 178–200 |
| 198 | Boysun tumani | 1722204 | 30.97 | 26.6 | 53.7 | 17.0 | 26.6 | 181–202 |
| 199 | Oltinsoy tumani | 1722201 | 30.74 | 13.7 | 50.6 | 21.1 | 37.6 | 183–201 |
| 200 | Koson tumani | 1710229 | 28.56 | 20.9 | 16.6 | 14.6 | 62.1 | 186–204 |
| 201 | Yakkabog‘ tumani | 1710250 | 27.96 | 15.7 | 33.5 | 26.7 | 35.9 | 196–202 |
| 202 | Ko‘kdala tumani | 1710240 | 27.74 | 10.4 | 8.2 | 29.4 | 62.9 | 173–206 |
| 203 | Dehqonobod tumani | 1710212 | 26.27 | 34.1 | 31.3 | 5.5 | 34.2 | 195–204 |
| 204 | Uzun tumani | 1722221 | 25.34 | 16.4 | 33.8 | 11.6 | 39.6 | 199–204 |
| 205 | Chiroqchi tumani | 1710242 | 24.69 | 18.3 | 15.2 | 26.5 | 38.8 | 195–205 |
| 206 | Qamashi tumani | 1710220 | 21.51 | 25.6 | 20.5 | 2.9 | 36.9 | 202–206 |

## Caveats

- Relative, not absolute; not a welfare or poverty measure (no
  district income/poverty series exists — Phase 8.3 regional only).
- Supply-side health components reward city hospital concentration;
  doctors/beds per 10,000 measure where facilities sit, not access
  or outcomes. Vaccination is near ceiling (95.3–100%) so its
  percentiles amplify tiny differences.
- Vegetation cover rewards irrigated/green geography; PM2.5 and
  vegetation are modelled (ACAG/Sentinel-2), the rest official.
- The two Namangan districts' rank ranges include a renormalisation
  artefact: raising the Environment weight cannot hurt a district
  with no Environment domain, because weights renormalise over its
  three present domains (and leave-one-out scenarios that would
  leave it with two domains are unscored, shown empty in the CSV).
- Equal weights are a choice, not a finding. Sobir may reweight;
  rerunning the script with new `BASE_WEIGHTS` republishes scores,
  ranks, sensitivity and this document.
- District boundaries/administrative history (Phase 8.1) do not
  affect a single-year cross-section, but scores must not be
  differenced across boundary changes in future annual editions
  without the crosswalk.
