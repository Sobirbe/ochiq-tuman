# Health domain sensitivity

How much the composite depends on what goes into its health domain. Only that domain changes between scenarios; weights and missing-data rules are unchanged, and H0 reproduces every published rank. Nothing here alters the published index.

Reproduce: `python3 scripts/build_health_sensitivity.py`. Machine-readable results: `data/health_sensitivity.json` (including changes by region) and `data/health_sensitivity.csv` (per district).

| Scenario | Districts scored | Health score change, median / max | Spearman | Kendall τ-b | Rank change, median / max | Moving 10+ places |
|---|---|---|---|---|---|---|
| H0 Current four health indicators | 206 | 0.0 / 0.0 | 1.0 | 1.0 | 0 / 0 | 0 |
| H1 Without physician density | 206 | 5.33 / 14.76 | 0.9905 | 0.9227 | 5 / 28 | 44 |
| H2 Without hospital beds | 206 | 5.53 / 19.7 | 0.9894 | 0.9137 | 5 / 25 | 53 |
| H3 Without physicians and beds | 206 | 12.13 / 42.07 | 0.9486 | 0.8021 | 11 / 53 | 119 |
| H4 Without both disease-incidence indicators | 206 | 12.13 / 42.07 | 0.9606 | 0.8371 | 9 / 63 | 100 |
| H5 Measles vaccination restored (2025) | 206 | 4.66 / 16.55 | 0.993 | 0.9305 | 5 / 22 | 34 |
| H6 Physician density for 2024 instead of 2025 | 206 | 1.52 / 17.26 | 0.9964 | 0.9578 | 2 / 24 | 15 |

## Cities and rural districts

City = 31 city territories plus the 12 districts of Toshkent city (43); the other 163 are districts. A negative signed change means a better rank on average.

| Scenario | Cities: median change | Cities: mean signed | Districts: median change | Districts: mean signed |
|---|---|---|---|---|
| H1 | 1 | +2.42 | 5 | -0.64 |
| H2 | 3 | +2.02 | 6 | -0.53 |
| H3 | 10 | +10 | 13 | -2.64 |
| H4 | 4 | -2.02 | 11 | +0.53 |
| H5 | 4 | +0.63 | 5 | -0.17 |
| H6 | 0 | +0.02 | 3 | -0.01 |

## Reading

- Removing one infrastructure measure (H1 or H2) typically moves a district about 5 places.
- Removing both, or both incidence measures (H3, H4), matters much more: the two halves of the domain measure different things and often disagree.
- Without physicians and beds, cities rank 10 places worse on average: the infrastructure measures favour them.
- No indicator is removed on the strength of these results; that is a methodology decision.

## Physicians, 2024 to 2025

| Change in physician count | Cities (43) | Rural districts (163) |
|---|---|---|
| Median | +0.8% | +19.6% |
| Rising more than 20% | 7 | 79 |
| Falling more than 20% | 3 | 1 |

- The district sum rose from 105,013 to 111,426.
- The denominator is not the cause: published rates equal published counts divided by population in every year checked.
- The jump is concentrated in rural districts, so growth in city concentration does not explain it.
- SIAT dataset 2846 (source: Ministry of Health, annual administrative data) gives no note on a change of definition, coverage or classification. The national figure includes physicians not distributed to regions, and that remainder fell from about 2,480 to 990; reallocation could account for part of the rise, but the source does not say so.
- Cause: **unexplained**. The series break warning stays on profiles and reports.

Using 2024 physician density instead (H6) moves a typical district 2 places and 15 districts by 10 or more. It mixes reference years, so it is a test only.

## Limits of these indicators

- Urban hospitals serve surrounding rural residents, so per-resident supply in a city overstates what its own residents get, and understates rural access.
- A concentration of physicians or beds is not the same as access to care.
- Disease notifications reflect detection and reporting as well as illness; low figures may mean under-diagnosis.
- Measles vaccination is near saturation and tied for half of all districts, which is why it left the score (`docs/HEALTH_SCORE_REVIEW.md`).
