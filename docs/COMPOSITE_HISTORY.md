# Composite index: earlier methods

Current method: `docs/COMPOSITE.md`. Unchanged across both versions: four domains at 25% each, mid-rank percentiles (100 = best), no imputation, the same data years.

| Version | In use | Health domain | Minimum components | Results |
|---|---|---|---|---|
| v1 | from 2026-12-23 | doctors, beds, measles vaccination, viral hepatitis, acute intestinal infections (18 components in all) | 14 of 18 | `data/archive/composite_v1_2026-12-23.csv` |
| v2 (current) | from 2026-12-31 | as v1 without measles vaccination (17 in all) | 13 of 17 | `data/composite.csv` |

Weights were marked provisional when the index was first built and confirmed on 2026-12-23.

**Why v2:** measles vaccination was tied for half of districts, so it did not separate them.

**Effect (v1 to v2):** median rank change 5, maximum 22, 34 of 206 districts moved 10 places or more, 13 did not move.

Ranks from different versions should not be compared as change over time.

**Reproduce v1:** check out the commit before `859c0c4` and run `python scripts/build_composite.py`.
