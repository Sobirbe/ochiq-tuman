# Data dictionary
Machine-readable registry: `data/indicator_registry.json` (135 indicators, registry_version 1.3.1). Each indicator carries definition (five languages), unit, spatial support, aggregation method/weight, price basis, source institution/URL, coverage, revision/comparability notes, missing-value rules, quality and licence. `definition_status: provisional` where numerator/denominator are not yet verified from official methodology — those fields stay null rather than invented.

## Known series breaks

- `unemployment`: SIAT's national rate is 5.8% in 2017 and 9.3% in 2018. The Ministry of Employment attributed the rise to an improved accounting methodology ([Kun.uz, 2019-01-29](https://kun.uz/en/news/2019/01/29/the-unemployment-rate-in-uzbekistan-was-at-93-in-2018-ministry-of-labor)). Do not compare years across 2017/2018.
- `doctors_count`, `doctors_rate`: many districts change sharply in 2025 (86 of 206 rise by more than 20% in count) while the national total rises 4.6%. The figures are SIAT's own (dataset 2846); its notes give no explanation. Compare with caution.
