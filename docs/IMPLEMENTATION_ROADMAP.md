# Ochiq Tuman 2.0 — implementation roadmap

Baseline (Phase 0, 2026-12-26): `main` at `169b03b` (PR #44), live
v1.2.2 at https://sobirbe.github.io/ochiq-tuman/. Checker
(`scripts/check_site.py`) baseline failures, pre-existing and unrelated
to 2.0: `data/ochiq_tuman.xlsx` size/sha256 stale in manifest and
workbook codebook rows != registry. Fixing those is a data rebuild and
needs its own approval; they are recorded here, not silently absorbed.

Guardrails for every phase: missing stays missing, never zero; no fake
district precision (regional/national stays labelled context); nominal
money labelled current prices; projections separate from observations;
five languages with latest Uzbek Latin (Ö/Ğ/Ş/Ç); full citations only in
the Data centre, short source + year beside figures; neighbour
hover/click preserved; ecological analysis stays on Ochiq EcoAtlas.

| Phase | Scope | Status |
|---|---|---|
| 0 | Baseline, this roadmap, `docs/STATISTICAL_AUDIT.md`, `docs/KNOWN_LIMITATIONS.md`, progress record | Done 2026-12-26 (v1.2.3) |
| 1 | Critical: exact-year historical charts, no carry-forward; latest-available summaries labelled with actual year; observation helpers + coverage counts; regression tests | Done 2026-12-26 (v1.2.3) |
| 2 | Aggregation rules: no universal population weighting (wage by employed, unemployment by labour force, population ratios by population; weights from the observation year) | Done for analytical territory aggregates 2026-12-26 (v1.2.3); benchmarking `weight_method` for unemployment still says population — align in a data rebuild |
| 3 | Remove national self-comparison: no =100 column/chart/KPI or duplicate domain marks when the territory is the country itself | Done 2026-12-26 (v1.2.3) |
| 4+ | Remaining 2.0 programme items as specified by Sobir; each ships as its own verified increment | Pending specification/checkpoint |

Checkpoint rule: a phase is done only when merged, deployed and verified
on the live page (version + the specific fix), not on merge alone.
