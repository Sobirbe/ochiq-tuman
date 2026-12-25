# Release checklist — Ochiq Tuman 1.0.0 (Phase 15.0)

**1.0.0 cut 2026-12-23, quiet release — no announcement.** Decisions
confirmed: equal 25% composite weights, CC BY 4.0 data / MIT code /
ODbL boundaries, project-name citation, GitHub-issues corrections.
Historical checklist below retained as record. Phases 8.3–15.0 sit on a stacked local
branch (`phase-8-3-social` → … → `phase-15-0-release`, on top of live
Phase 8.2 / PR #13). Sobir: the morning sequence is approve → merge →
workflow paste → verify live → decide → (only then) announce.

## 1. Merge the stack (needs Sobir's approval cards)

- [ ] Sobir awake and approving GitHub cards (branch creation / push / PR /
      merge). Batch writes to minimise cards.
- [ ] Push the stack in order — 8.3 `6f3ed9e`, 9.0 `452ee2d`, 9.1 `b964c20`,
      10.0 `a70286e`, 10.1 `6bb6a65`, 10.2 `fe2b298`, 10.3 `5d87673`,
      11.0 `1b4ce3c`, 11.1 `2d2dbeb`, 12.0 `a78cee8`, 12.1 `81700ec`,
      13.0 `af6e07d`, 13.1 `2ff05ab`, 13.2 `cc0ece8`, 14.0 `223f91e`,
      15.0 (this phase) — or one PR from `phase-15-0-release` containing
      all fifteen phases. One PR is fewer approval cards; per-phase PRs
      give cleaner history. Either way the content is identical.
- [ ] Before merging: `python3 scripts/check_site.py` green on the tip
      (135 registry indicators, 538 translation rows), `node --check
      language.js` green.
- [ ] Merge under standing authorisation only after Sobir's approval taps;
      if a push is declined at the card, stop and ask — do not retry or
      work around it (Phase 8.1 lesson).

## 2. Workflow paste (Sobir only — Muse cannot edit workflow files)

In `.github/workflows/pages.yml`, "Stage public files" step, **add** these
two lines alongside the existing copy lines. Never replace the existing
`cp data/SIAT_panel.csv data/SIAT_dictionary.csv build/district_area.json _site/data/`
line — replacing it broke the live homepage on 2026-12-22.

```sh
cp data/economy_context.csv data/economy_context.json data/social_context.csv data/social_context.json data/finance_context.csv data/finance_context.json data/openbudget_context.csv data/openbudget_context.json data/population_projections.csv data/population_projections.json data/inequality.csv data/inequality.json data/benchmarking.csv data/benchmarking.json data/composite.csv data/composite.json data/thematic_maps.json data/mahalla_index.json data/mahalla_index.csv data/codebook.csv data/codebook.json data/data_manifest.json data/ochiq_tuman.xlsx _site/data/
cp version.json sitemap.xml robots.txt og-image.svg _site/
```

- [ ] Sobir commits the workflow edit to `main` (this also triggers a
      deploy). The first line is the accumulated 23 data files from
      Phases 8.2–12.0 (`docs/DATA_CENTRE.md`); the second deploys the
      Phase 15.0 root files. Until then embedded copies and raw-GitHub
      fallbacks keep the site working, and the data centre marks those
      files "pending deploy".
- [ ] After the files return 200 live: clear pending marks via `DEPLOYED`
      in `scripts/build_data_centre.py`, regenerate manifest/codebook,
      small follow-up PR.

## 3. Live verification (merged ≠ live)

- [ ] Pages deploy run succeeded (watch for the transient artifact error;
      re-run or next merge redeploys; report merged-not-live meanwhile).
- [ ] https://sobirbe.github.io/ochiq-tuman/ loads with rendered data:
      selectors enabled, no "error loading data", freshness line shows
      23 December 2026.
- [ ] `data/SIAT_panel.csv`, `data/district_area.json`,
      `data/indicator_registry.json` return 200; after the workflow paste,
      spot-check `data/data_manifest.json`, `data/codebook.json`,
      `data/ochiq_tuman.xlsx`, `version.json`, `sitemap.xml`,
      `robots.txt`, `og-image.svg`.
- [ ] One district profile end to end (search in Cyrillic, sector tabs,
      composite block, benchmarking lines, mahalla list + one Ochiq Mahalla
      deep link, projection dashed line).
- [ ] `map.html`: statistical indicator (e.g. wage), classification switch,
      animation, PNG + CSV export, Tashkent inset, district zoom.
- [ ] Data centre loads the catalogue; one download and one research-tool
      export work; codebook Definition disclosure renders.
- [ ] Mobile glance on a real phone **[Sobir]**: topbar, sector swipe row,
      Land sector in Russian, Leaflet tiles/zoom, Open-Meteo current
      values, iOS Safari if available.
- [ ] Update merge-watch watermark + tracked item `goal_062dfd576153`;
      report PR/deploy/live links to Sobir.
- [ ] Cut version `1.0.0` (drop `-rc.1`) in `version.json`, `CHANGELOG.md`,
      README and `CITATION.cff` in a small follow-up PR once verified.

## 4. Decisions pending Sobir (none block the merge)

1. **Sector taxonomy** (`docs/UI_REDESIGN_PROPOSAL.md`): A current ·
   B audit-6 · C short-6 · D audit+Overview 7 tabs (recommended:
   Overview · People · Economy & work · Housing & services · Environment ·
   Budget · Region). Sub-decisions: regional rows stay in Region vs move to
   themes; map sector row filters whole catalogue vs environment only.
   Layout changes remain proposal-first; polish already shipped locally
   either way.
2. **Composite weights** (`docs/COMPOSITE.md`): confirm equal 25% domain
   weights or change weights/components; rerunning
   `scripts/build_composite.py` republishes scores and sensitivity.
3. **Native review** (`docs/LANGUAGE_QA.md`): Karakalpak first — labels,
   definitions, uncertain strings, announcement draft below; then Uzbek /
   Russian calques. Karakalpak district names need a verified source
   (0/206, left null).
4. **Boundary GeoJSON simplification**: ≈4.1 MB (≈1.3 MB gzip) dominates
   slow-connection load; simplification trades boundary fidelity for speed.
5. **Open Budget / district budgets**: 5-minute logged-out browser check
   for export/API documentation, else send the draft MEF data request in
   `docs/OPEN_BUDGET_INVENTORY.md`. Same route could unlock district
   budget execution (Phase 9.0 gap).
6. **Licence and citation author**: project-level code/data licence;
   `CITATION.cff` author currently the project name (site carries no author
   credit per Sobir's preference) — confirm or add personal attribution
   there only.
7. **Corrections contact**: confirm channel for the README placeholder
   (GitHub issues by default; no personal details published without
   confirmation).
8. **Optional depth**: GESIS registration for 1989 census district
   population (academic-only), yearbook acquisition for pre-2010 data,
   lex.uz act texts for secondary-report crosswalk events, ACAG
   citation/DOI, reverse link in the ochiq-mahalla repo
   (`docs/MAHALLA_INTEGRATION.md`), search suggestion-list accessibility
   improvement (Phase 14.0 note).

## 5. Announcement drafts — DRAFT ONLY, do not publish without Sobir's approval

Facts used in every draft (verify against the live site before use): 206
districts, 14 regions, 135 indicators (81 district-level), five languages, district data from
2010 (population 2026, most series 2025), national context from 1991,
honest geography, downloads/codebook/Excel, free with source attribution.
Karakalpak draft needs native review before any use.

### Uzbek (Latin) — draft

> **Ochiq Tuman — O‘zbekiston tumanlari bo‘yicha ochiq ma’lumotlar**
>
> O‘zbekistonning barcha 206 tumani va tuman darajasidagi shahri bo‘yicha
> 135 ta ko‘rsatkich (81 tasi tuman darajasida) bitta saytda: aholi, iqtisodiyot, ish haqi, ta’lim va
> sog‘liqni saqlash, uy-joy va kommunal xizmatlar, havo sifati va atrof-
> muhit, byudjet konteksti. Har bir raqamda yil, birlik va manba
> ko‘rsatilgan; hududiy yoki milliy ma’lumot tuman qiymati sifatida
> berilmaydi, yetishmayotgan ma’lumot esa nol bilan to‘ldirilmaydi.
> Interaktiv xaritalar, tumanlar reytingi va taqqoslash, 2035-yilgacha
> aholi prognozi (prognoz ekani aniq belgilangan), CSV/Excel yuklab olish
> va ko‘rsatkichlar ta’riflari — besh tilda: o‘zbek (lotin va kirill),
> qoraqalpoq, rus va ingliz tillarida.
>
> https://sobirbe.github.io/ochiq-tuman/

### Russian — draft

> **Ochiq Tuman — открытые данные по районам Узбекистана**
>
> 135 показателей (81 на уровне районов) по всем 206 районам и городам
> районного уровня Узбекистана на одном сайте: население, экономика, заработная плата,
> образование и здравоохранение, жильё и коммунальные услуги, качество
> воздуха и окружающая среда, бюджетный контекст. У каждой цифры указаны
> год, единица измерения и источник; региональные и национальные данные не
> выдаются за районные, а отсутствующие значения не заменяются нулями.
> Интерактивные карты, рейтинги и сравнение районов, прогноз населения до
> 2035 года (явно обозначен как прогноз), загрузка CSV/Excel и определения
> показателей — на пяти языках: узбекском (латиница и кириллица),
> каракалпакском, русском и английском.
>
> https://sobirbe.github.io/ochiq-tuman/

### English — draft

> **Ochiq Tuman — open district data for Uzbekistan**
>
> 135 indicators (81 district-level) for 206 districts and
> district-level cities of Uzbekistan on one site: population, economy, wages, education and
> health, housing and utilities, air quality and environment, budget
> context. Every figure carries its year, unit and source; regional and
> national data are never presented as district values, and missing data
> are never filled with zeros. Interactive maps, district rankings and
> comparison, population projections to 2035 (labelled as projections),
> CSV/Excel downloads and indicator definitions — in five languages:
> Uzbek (Latin and Cyrillic), Karakalpak, Russian and English.
>
> https://sobirbe.github.io/ochiq-tuman/

### Karakalpak — draft, native review required before use

> **Ochiq Tuman — Ózbekstan rayonları boyınsha ashıq maǵlıwmatlar**
>
> Ózbekstannıń barlıq 206 rayanı hám rayon dárejesindegi qalası boyınsha
> 135 kórsetkish (81 rayon dárejesinde) bir saytta: xalıq, ekonomika, miynet haqı, bilimlendiriw
> hám densawlıqtı saqlaw, turaq jay hám kommunal xızmetler, hawa sapası hám
> átirap-ortalıq, byudjet konteksti. Hár bir sanda jıl, ólshem birligi hám
> derek kórsetilgen; aymaqlıq yamasa milliy maǵlıwmat rayon mánisi sıpatında
> berilmeydi, joq maǵlıwmat nol menen toltırılmaydı. Interaktiv kartalar,
> rayonlar reytingi hám salıstırıw, 2035-jılǵa shekem xalıq prognozı
> (prognoz ekenligi anıq belgilengen), CSV/Excel júklep alıw hám
> kórsetkishler anıqlamaları — bes tilde: ózbek (latın hám kirill),
> qaraqalpaq, rus hám inglis tillerinde.
>
> https://sobirbe.github.io/ochiq-tuman/

## 6. After release

- Maintenance cadence and procedures: `docs/MAINTENANCE.md`.
- First scheduled checks: SIAT monitor monthly; Open Budget season
  aggregates each season; native-review round; taxonomy/composite
  decisions implemented as their own phases if Sobir chooses them.
