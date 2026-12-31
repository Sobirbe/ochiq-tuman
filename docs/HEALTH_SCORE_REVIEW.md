# Health score: evidence for a decision (2026-12-31)

**Decision (2026-12-31): option 2, drop vaccination from the score.** The figures below compare the old 18-component score with that option.

**Problem.** `vaccination_measles` is tied for 102 of 204 districts (percentile 75.4), so it adds little to telling districts apart, yet carries one fifth of the health domain.

**Test.** Health domain recomputed from the other four components; domain weights unchanged.

| Effect on overall rank | Value |
|---|---|
| Median change | 5 places |
| Largest change | 22 places |
| Districts moving 10 places or more | 33 |

Largest reconstruction error of the current health score from stored components: 0.04 points.

**Options.** (1) Keep as is and state the tie. (2) Drop vaccination from the score, keep it on profiles. (3) Replace it with an indicator that varies between districts, if one is published.

Reproduce: the figures come from `data/composite.json` (`component_pct`).
