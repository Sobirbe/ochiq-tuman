# Maintenance — Ochiq Tuman

How the observatory is kept current after the Phase 15.0 release package.
Status at writing (2026-12-23): phases 8.3–15.0 are implemented locally on
a stacked branch, not merged/live; this document describes the steady state
once `docs/RELEASE_CHECKLIST.md` is completed. Maintainer-only actions are
marked **[Sobir]** (workflow-file edits, approvals, external requests,
announcements); everything else can be prepared by Muse under the standing
authorisations recorded in the project memory (merge own PRs when checks
pass, report each merge; batch GitHub writes to minimise approval cards).

## Principles that maintenance must not break

- Honest geography: district-measured / district-aggregated-from-grid /
  point-station / regional context / national context, badged; regional
  values never copied into districts or used to rank them.
- Missing stays missing, never zero; placeholder all-zero years/series are
  dropped whole and documented in `docs/GAPS.md`.
- Official / derived / secondary / modelled / projected / real-time values
  labelled and never spliced (ACAG PM2.5 ≠ Open-Meteo PM2.5; allocated ≠
  executed; plans ≠ execution; nominal ≠ real).
- Every figure keeps year, unit, source and coverage; registry first, then
  publication; five-language labels or a marked translation gap.
- Layout changes are proposal-first; one sector visible at a time; no
  duplicated headings; centred titles; no author credit on the site.
- A merged PR is not live until the Pages deploy succeeds **and** the live
  site is verified, including rendered data loading (the 2026-12-22
  workflow incident: files returned 200 while the homepage showed a
  data-loading error).

## Update calendar by source

| Source | Cadence to check | What changes | Builder / procedure |
|---|---|---|---|
| SIAT district panel (population, economy, social, amenities) | Monthly monitor; annual values typically land in the first half of the following year — verify against SIAT release practice each cycle, do not assume dates | New year column values; occasional revisions to past years; classifier changes | SIAT pipeline below, then inventory builders for affected sections |
| SIAT classifier / SOATO names | With every panel refresh; immediately if a district is formed/renamed | Names, region membership, new/abolished units | Names rebuild + `build_admin_history.py`; crosswalk event with legal act; break flags |
| SIAT regional/national context (GRP, agriculture, emissions, waste, education/social, COFOG) | Annual, with panel | Context tables in Region sector / Overview | `build_siat_environment.py`, `build_siat_economy.py`, `build_siat_social.py`, `build_public_finance.py`, `build_historical.py` |
| Ministry of Economy and Finance budget execution | When MEF publishes a new regional execution year (2018 and 2023 published so far; sparse, as published, no interpolation) | `finance_context` regional rows | `build_public_finance.py`; keep execution vs plan distinct |
| Open Budget (participatory budgeting) | Each season (two per year) | National season aggregates; regional allocated funds | Portal blocks automated access: use only a documented export/API if one appears, an official MEF release, or a CC BY compilation flagged `secondary`; never scrape or bypass. Draft MEF request in `docs/OPEN_BUDGET_INVENTORY.md` **[Sobir to send]** |
| Ochiq Mahalla layers (PM2.5, satellite, mahalla index) | When ochiq-mahalla publishes new annual layers; PM2.5 ACAG annual means lag about a year | District exposure/vegetation/LST/built-up/deficit; mahalla counts, ranges, links | `build_pm25_district.py`, `build_satellite_environment.py`, `build_mahalla_index.py` (source-path args), then dashboard/thematic rebuild |
| Boundaries / area (pdlpad/SOATO) | Only on a deliberate revision bump | GeoJSON, area, density, locator, mini-maps | Pin revision in `build_boundaries.py`; `validate_map_crosswalk.py`; `build_area.py`; simplification level is **[Sobir]** decision (GeoJSON ≈4.1 MB, ≈1.3 MB gzip) |
| Open-Meteo current weather/PM2.5 | Live at view time; no maintenance | Headline tiles, point context | None; verify attribution and graceful failure after any API change |
| Derived analysis (projections, inequality, benchmarking, composite) | After every panel/context refresh; projections re-based when a new population year lands | Scores, ranks, Gini/Theil, scenario tables, backtest | `build_projections.py`, `build_inequality.py`, `build_benchmarking.py`, `build_composite.py`; composite weights **[Sobir]** |
| Definitions, glossary, translations | With every new indicator; native review when reviewers available (Karakalpak first) | Registry definitions, codebook, `language.js` | `build_definitions.py` (registry fields only), proofread per `docs/LANGUAGE_QA.md` |
| Data centre (codebook, workbook, manifest) | Last step of every data change | Checksums, sizes, row counts, Excel sheets | `build_data_centre.py` (byte-identical regeneration) |

## SIAT refresh procedure

1. Monitor: `python3 scripts/monitor_siat.py` — check for new years,
   revised values, catalogue changes. Record what changed; a silent
   revision is still a change to disclose in the changelog.
2. Download/normalise into staging only: `download_siat_series.py`,
   `normalize_siat.py`, `recalculate_siat.py`. Never overwrite the published
   panel directly from a raw pull.
3. Compare: `compare_siat.py` (baseline vs candidate; derived rows and
   multi-URL sources are handled — see the 6.8.1 fix) and
   `stage_siat_update.py` regression staging. Inspect every large
   year-on-year jump against the administrative crosswalk before accepting:
   a formation/merger/transfer must gain a crosswalk event and break flag,
   not pass as growth.
4. Placeholder audit: any new year that is all-zero (or zero for every
   district in a series with real history) is dropped whole; zeros for
   not-yet-formed districts publish as missing; genuine zeros stay.
   Geography re-verification for any new dataset (district rows in the
   catalogue do not guarantee district values — the district-agriculture
   trap, Phase 8.2).
5. Rebuild affected context/derived/presentation data in README build
   order, ending with `build_definitions.py` (if labels changed) and
   `build_data_centre.py`.
6. Cache-busting: run `python3 scripts/bump_build.py` after any site/data
   change — it stamps a content-hash build id into the pages,
   `language.js?v=…` and `version.json`, and every data fetch carries
   `?v=<build>`, so deploys show immediately without hard-refresh.
   `check_site.py` fails if the stamp is stale. Data-centre download
   links stay clean URLs.
7. Checks: `python3 scripts/check_site.py`, `node --check language.js`,
   headless desktop/mobile screenshots in English/Uzbek/Russian/Karakalpak,
   independent spot-checks of changed values against SIAT, local serving.
8. Update freshness line date (five languages), `version.json`,
   `CHANGELOG.md`, `PROJECT_PROGRESS.md`, registry coverage/years, gaps
   register if a gap closes or opens.
9. Ship: one PR per refresh where possible (batch GitHub writes), merge
   under standing authorisation when checks pass, then deploy + live
   verification below. Report merged-but-not-live plainly if the deploy
   fails (transient GitHub artifact errors happened three times on
   2026-12-22; re-running the deploy or the next merge redeploys).

## Annual tasks

- New population year: re-base projections, refresh backtest, update
  benchmarking peer groups only by the published rule (unit type + size
  bands) and disclose membership changes; composite re-score with
  sensitivity; inequality convergence update.
- Administrative-history sweep: new formations/renames/transfers from
  lex.uz/president.uz; pin down act texts for secondary-report events;
  Karakalpak district-name source check (still 0/206).
- Source-inventory refresh: SIAT sections 1/2/3 leaf counts and geography
  verification; finance/Open Budget access re-check (documented API/export
  yet?); data.egov.uz district sets; GESIS/yearbook pre-2010 options
  **[Sobir-side]**.
- Language review round: uncertain strings in `docs/LANGUAGE_QA.md`,
  glossary consistency, definition native review status per language.
- QA round: `docs/QA_REPORT.md` checklist re-run (statistical,
  geographical, functional, accessibility, performance, languages, mobile
  matrix); real-device glance **[Sobir]** (tiles, zoom, Open-Meteo, iOS
  Safari).
- Release: version bump (below), changelog entry, announcement only with
  **[Sobir]** approval of the exact text.

## Versioning

- `version.json` at the repository root is the machine-readable record:
  `version`, `date`, `status`, `data_as_of`, `phases_live`,
  `phases_local`, `indicators`, `districts`, `languages`.
- Semantic-style versions for the site+data package: patch for data
  refreshes and fixes, minor for new indicators/features, major for
  breaking data-schema or taxonomy changes. Pre-release suffix (`-rc.N`)
  until the stack is merged, deployed and verified live; `1.0.0` is cut
  only at that point, with the announcement decision.
- Every version bump updates `version.json`, `CHANGELOG.md`, the README
  release-status line and citation, `CITATION.cff` (`version`,
  `date-released`), and the five-language freshness line. The checker
  verifies these agree.

## Deploy checklist (every merge)

1. PR checks green (`check_site.py`, node syntax, screenshots, spot-checks).
2. Merge; watch the Pages deploy run to success — a merged PR is not live
   until then. If the deploy fails on the transient artifact error, re-run
   it **[Sobir if the button needs him]** or let the next merge redeploy;
   report merged-not-live meanwhile. The merge-deploy watch (tracked item
   `goal_062dfd576153`, ~30-minute cron) rechecks failed deploys, including
   manual re-runs, and reports once when live.
3. Verify live: homepage and `map.html`/`history.html` load with rendered
   data (selectors enabled, no data-loading error), `data/SIAT_panel.csv`
   and `data/district_area.json` return 200, the changed feature is visible,
   byte sizes match the local build where applicable, one district profile
   and one map indicator checked end to end.
4. New data/root files deploy only if named in the Pages workflow copy
   lines. Muse cannot edit workflow files; **[Sobir]** adds lines —
   always **add alongside, never replace** the existing
   `cp data/SIAT_panel.csv data/SIAT_dictionary.csv build/district_area.json _site/data/`
   line (replacing it broke the live homepage on 2026-12-22). The full
   accumulated paste is in `docs/RELEASE_CHECKLIST.md`. After files deploy,
   clear pending-deploy marks via `DEPLOYED` in
   `scripts/build_data_centre.py` and regenerate the manifest.
5. Update the merge-watch watermark/tracked item and report to Sobir with
   PR, deploy and live-verification links.

## Rollback

- Site/data rollback is a revert PR (or revert of the merge commit) followed
  by the same deploy + live verification; GitHub Pages serves the last
  successful deploy, so a failed deploy leaves the previous live version
  untouched — prefer fixing forward for transient deploy errors.
- Data rollback: published files are versioned in git; restore the previous
  panel/context/manifest set together (never mix panel and manifest from
  different versions — checksums would lie), rebuild derived files, re-run
  checks, note the rollback and reason in `CHANGELOG.md`.
- Never roll back by editing workflow files to drop copy lines; removing a
  deployed data file breaks lazy fetches that expect it. Deprecate in the
  manifest instead.

## Long-term risks and open decisions

Tracked in `docs/RELEASE_CHECKLIST.md` and `docs/GAPS.md`: sector taxonomy
(Option D recommended), composite weights, Karakalpak native review and
district names, boundary GeoJSON simplification, Open Budget/MEF data
access, district budgets, pre-2010 district data, ACAG citation/DOI,
project licence and citation author, corrections contact, search
suggestion-list accessibility improvement (Phase 14.0 note).

## Static district pages

`district/<slug>.html` (Uzbek canonical) plus `.uzc/.kaa/.ru/.en` variants
for all 206 districts, generated by `scripts/build_static_pages.py` from
published data — never hand-edit. Generation runs inside the existing CI
build step via `scripts/build_area.py`, so no workflow copy-line change is
needed. Former-name aliases (e.g. Toytepa) redirect to the current slug.
Regenerate `sitemap.xml` district entries if slugs ever change;
`check_site.py` guards count, slug uniqueness, sitemap and spot values.

## Data health (Phase 14)
Revision log: `data/maintenance/revision_log.csv` (never silently overwrite historical observations; quarantine material unexplained discrepancies, preserve last validated production dataset when a source is unavailable). Health = last successful update, latest source release, indicators checked/updated, failed sources, revisions, missing observations, pending validation, production version (version.json).
