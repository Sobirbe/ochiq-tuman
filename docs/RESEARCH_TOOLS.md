# Research tools (Phase 12.1)

Implemented locally 2026-12-23, stacked on 12.0, not merged/live.

The tools live inside the research data centre section of `index.html`
(`#datacentre`), below the codebook. No new page, no new navigation, the
cleaner sector layout is untouched. Everything computes in the browser
from the already-deployed `data/SIAT_panel.csv` (lazy-loaded when the
section is approached, with `data/SIAT_dictionary.csv`,
`data/codebook.json` and `data/district_names.json` for labels, units and
regions; raw-GitHub fallback while codebook/names files are pending
deploy). No server, no new data files, no workflow copy-line additions.

## Scope — panel indicators only

The tools cover the **54 SIAT panel indicators** (206 districts,
2010–2026) — the district-measured series. Regional, national and
environmental context series are deliberately **not** in the correlation
explorer: correlating a regional value copied across its districts would
fake district precision. Those series stay in their sectors, the thematic
map catalogue and the data-centre downloads. Missing values are excluded
pairwise/indicator-wise and counted; they are never treated as zero.

## Tools

1. **Descriptive statistics** per indicator-year: n, missing districts,
   simple mean, weighted mean, median, sample standard deviation (n−1),
   first/third quartiles (linear interpolation, type 7), minimum and
   maximum with district names, unit. Weighting follows Phase 10.2:
   wage is employment-weighted, rates/shares/per-capita indicators are
   population-weighted, counts and totals show no weighted mean (a
   population-weighted mean of a count is not a meaningful district
   statistic) — the table says which.
2. **Correlation explorer**: two indicators + year, Pearson r and
   Spearman ρ (mid-ranks for ties), pairwise n, scatter plot with
   district identification on hover (tooltip) and click. Optional log10
   scale on both axes, positive values only, with the reduced n shown.
   Caveats are printed under the chart in five languages: ecological
   (district-level) correlation is not evidence about households or
   causation; nominal indicators share price growth; administrative
   boundary breaks can move values; outliers can dominate Pearson r, so
   compare Spearman ρ and the log scale.
3. **Panel export builder**: tick indicators, choose year range and
   region (all 14 or one), download CSV long (one row per observation,
   missing observations omitted) or wide (one column per indicator,
   missing empty). Every export carries a `#` metadata header: source,
   licence/attribution, indicators, years, geography
   (`district_measured`, SOATO), missing-value rule, nominal-prices note,
   definitions-drafted/native-review-pending note and citation instruction. A matching
   **codebook subset** CSV (labels in five languages, unit, theme,
   spatial support, polarity, quality, calculation, coverage, source
   URLs, licence, definition status) downloads for the same ticked
   indicators.
4. **District comparison export**: 2–4 districts (defaults Nukus shahri
   and Chilonzor tumani) × ticked indicators × year range, long CSV with
   the same metadata header. This extends the history explorer's
   two-district chart export to multi-indicator, multi-district research
   extracts.

All labels, caveats and status messages are in five languages
(uz / uz-Cyrl / kaa / ru / en); numbers are localised. Indicator and
region names come from the codebook and district-names files (Karakalpak
region/district names are still unsourced and fall back to Uzbek Latin,
never invented).

## Worked examples (checker-verified)

- **Wage, 2025** (206/206 districts): simple mean 3,977,616 UZS,
  employment-weighted mean 4,201,103 UZS, median 3,404,340 UZS, sample
  SD 1,574,554 UZS, Q1 3,080,524, Q3 4,106,090, minimum Parkent tumani
  2,469,143, maximum Uchquduq tumani 11,424,134.
- **Wage × retail turnover per capita, 2025**: Pearson r = 0.679,
  Spearman ρ = 0.423, n = 206; log10 scale r = 0.633 (ρ unchanged).
  The Pearson–Spearman gap is the outlier/skew warning in action.
- **Doctors per 10,000 × hospital beds per 10,000, 2025**: r = 0.831,
  ρ = 0.587, n = 206; log scale drops one zero-bed district, n = 205,
  r = 0.790, ρ = 0.605.

`scripts/check_site.py` recomputes these independently from the panel
and checks the rounded values above, the tool UI tokens, the five
language caveat/weighting strings, and that the export metadata header
keeps its source/licence/missing-value lines.

## Limitations

- Panel indicators only (see scope above); no regression, no
  significance tests, no causal claims — correlation output is
  descriptive.
- Exports are generated client-side; very wide selections are still
  small (full panel long export is under 200k rows).
- Formal indicator definitions were drafted in five languages in
  Phase 13.1 (native review pending) and are included, with their status
  flag, in every codebook subset export.
- Comprehensive browser/mobile QA remains pending (headless desktop and
  mobile screenshots in en/uz/ru/kaa were inspected for this phase).
