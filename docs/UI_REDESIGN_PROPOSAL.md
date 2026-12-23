# Phase 13.0 — UI/UX: polish + Option D taxonomy (Implemented 2026-12-23)

Status: **Implemented 2026-12-23.** Sobir approved the recommendation
(calm landing + Option D tabs) on 2026-12-23 after the 8.3–15.0 stack shipped
live (PR #14). The landing shows on first visit / `?home=1`; deep links and
returning visitors go straight to the profile. Regional rows stay in Region;
old `?sector=` values are aliases (air/land/heat-water → environment,
housing → housing-services, regional → region); the map page uses the same
seven tabs filtering the whole catalogue by theme. People holds education and
health; Housing & services holds utilities, housing stock/rooms and
commissioned facilities/networks; Budget holds national and regional finance /
Open Budget context. Karakalpak labels for the new strings are drafted,
native review pending. The proposal text below is kept as the decision record.

## 1. Polish implemented within the current layout

No restructuring: same top row, same sector row
(Overview · Air · Land · Heat & water · Housing · Region), one panel visible,
same blocks in the same places on `index.html`, `map.html`, `history.html`.

- **Typography/spacing:** body line-height 1.55; heading scale h1 clamp (unchanged
  size, tighter leading), h2 22px, h3 18px, centred headings retained; paragraph
  rhythm; tabular numerals in tables and headline tiles so columns align.
- **Focus states:** global `:focus-visible` 3px outline (`#b45309`) on every
  interactive element (previously only sector buttons and mini-maps had one).
- **Touch targets:** buttons, selects, search inputs, language summary and sector
  buttons now ≥44px tall (sector buttons were ~37px); map range/checkbox rows 44px.
- **Mobile topbar fix:** at 390px the search box collapsed to a pill and the
  language selector was clipped off-screen (before-screenshot evidence). The
  topbar now wraps: name + data-centre link + language on row 1, full-width
  search on row 2. Same components, no new navigation.
- **Tables:** header row shaded (`#f0f4f8`, semibold), row hover, cell
  line-height 1.45, long words wrap instead of overflowing.
- **Badges/buttons:** map badges semibold; consistent hover border colour;
  link underline offset; placeholder colour darkened to pass AA.
- **Muted text darkened:** `#536779` → `#47586a` for small/bench/freshness text.
- **Reduced motion:** `prefers-reduced-motion` disables transitions/animations.
- **Print stylesheet (district profile):** header, pickers, sector bar, status
  and the data-centre section are hidden; **all sector panels print** (the
  on-screen one-panel rule is lifted only on paper), black text, 14mm margins,
  sections avoid page breaks. Map/history print similarly simplified.
- **Freshness signalling:** a centred line under the district name (and on
  map/history pages), five languages:
  "Data as of 23 December 2026 · district panel 2010–2026 (population 2026,
  most series to 2025) · every figure shows its year and source."
  The date is the data-manifest generation date; update it when data refresh.
- **Headings audit:** section headings are centred throughout. Remaining
  repeats are deliberate: each panel title mirrors its sector tab (needed for
  print and screen readers, since the tab bar is hidden in print), and the
  top-row "Research data centre" link mirrors that section's heading (anchor
  target). No other duplicated headings found. Two headings are authored in
  English ("Mahallas in this district", "Research data centre") and translated
  via `language.js` rows, as before.

### Contrast (WCAG 2.x ratios, computed)

| Pair | Ratio | AA normal text (≥4.5) |
|---|---:|---|
| Body `#172b43` on `#f5f7fa` / white | 13.37 / 14.35 | pass |
| Muted (old) `#536779` on white | 5.86 | pass |
| Muted (new) `#47586a` on white | ~7.3 | pass |
| Bench (old) `#5b6b7c` on white | 5.47 | pass |
| Link `#185c91` on white | 7.05 | pass |
| White on header `#15344e` | 12.86 | pass |
| Header link `#bfe0f2` on `#15344e` | 9.28 | pass |
| Teal `#287a86` on white (badges/accents) | 4.98 | pass |
| Focus outline `#b45309` on white | ~5.0 | pass (non-text needs ≥3) |
| Selected-district orange `#d97706` on white | 3.19 | graphical object ≥3: pass; never used for text |

No text colour in the current design fails AA. The orange is used only for
map fills/outlines, never for text.

## 2. The taxonomy problem

The sector row is environment-shaped because the environmental phases built it:
four of six tabs (Air, Land, Heat & water, Housing) are environmental, while
everything added since — economy, social infrastructure, public finance,
Open Budget, projections, inequality, composite, mahallas — is stacked inside
**Overview** (now the longest panel by far) or **Region**. A visitor looking
for wages, doctors or the budget must guess they live under "Overview";
a visitor looking for emissions must guess "Region". The audit of foreign
comparators (Observatoire des territoires, Census Reporter, ONS) flagged this
as the top borrow: theme structure first.

## 3. Options measured

Label widths measured in Chromium canvas at the sector-button font
(600 14px system-ui), row total = text + 26px padding/border per button +
6px gaps. Desktop content width is 1052px (1100px main − padding); the row
must fit one line there in all five languages. Mobile keeps the swipeable row.
Draft translations below need native review (Phase 13.1), Karakalpak especially.

| Option | Tabs | Worst language row width | Fits 1052px desktop | Fits ~720px tablet |
|---|---|---:|---|---|
| A. Current | Overview · Air · Land · Heat & water · Housing · Region (6) | ru 517px | yes | yes |
| B. Audit, no Overview | People · Economy & work · Housing & services · Environment · Budget · Region (6) | ru 773px | yes | no (swipes) |
| C. Short labels | Overview · People · Economy · Services · Environment · Region (6) | ru 630px | yes | yes |
| D. Audit + Overview | Overview · People · Economy & work · Housing & services · Environment · Budget · Region (7) | ru 849px | yes | no (swipes) |

Full per-language totals (px): A en 499 / uz 468 / cy 492 / ru 517 / kaa 461;
B 661 / 639 / 711 / 773 / 743; C 550 / 544 / 591 / 630 / 586;
D 757 / 729 / 802 / 849 / 827. Even seven tabs fit one desktop line in every
language, with ~200px to spare — the one-row rule is not the constraint;
tablet/mobile swipe length is.

Draft labels (en / uz-Latn / uz-Cyrl / ru / kaa):
People = Aholi / Аҳоли / Население / Xalıq;
Economy & work = Iqtisodiyot va ish / Иқтисодиёт ва иш / Экономика и работа /
Ekonomika hám jumıs; Housing & services = Uy-joy va xizmatlar /
Уй-жой ва хизматлар / Жильё и услуги / Úy-jay hám xızmetler;
Environment = Atrof-muhit / Атроф-муҳит / Окружающая среда / Qorshaǵan ortalıq;
Budget = Budjet / Бюджет / Бюджет / Byudjet; Region = Hudud / Ҳудуд / Регион /
Aymaq; Overview = Umumiy / Умумий / Обзор / Ulıwma;
Economy = Iqtisodiyot / Иқтисодиёт / Экономика / Ekonomika;
Services = Xizmatlar / Хизматлар / Услуги / Xızmetler.

## 4. Migration mapping (every current block)

Current → proposed (options B/D; C merges Budget into Region and shortens names):

| Current location | Block | Proposed tab |
|---|---|---|
| Overview | Population trend + admin-history timeline + break notes | People |
| Overview | Population projection 2030/2035 | People |
| Overview | National-context population 1991– | People (labelled national) |
| Overview | Composite index + domain bars | Overview (stays; it summarises all tabs) |
| Overview | Latest statistics: Population & employment group | People / Economy & work (split by indicator) |
| Overview | Latest statistics: Economy group | Economy & work |
| Overview | Latest statistics: Health & infrastructure / Education groups | Housing & services |
| Overview | Public finance (national context) | Budget |
| Overview | Open Budget (national, seasons) | Budget |
| Overview | Mahallas in this district | People |
| Air | PM2.5 exposure chart + current PM2.5 link | Environment |
| Land | Vegetation, built-up table + mini-maps | Environment |
| Heat & water | LST, water deficit, withdrawal, current temperature | Environment |
| Housing | Sewage/gas/hot-water/heating shares | Housing & services |
| Region | Environmental regional context (emissions, forest, waste…) | Environment (regional rows) or Region — decide |
| Region | Regional economic context (GRP, agriculture) | Economy & work (regional rows) or Region |
| Region | Regional social context (preschool, schools, poverty…) | Housing & services / People (regional rows) or Region |
| Region | Regional budget execution | Budget |
| Region | Open Budget regional allocations | Budget |
| Region | Inter-district inequality table + wage-Gini chart | Economy & work |
| Below sectors | Research data centre + codebook + tools | unchanged (not a sector) |
| Map page | Sector row filters environmental small multiples | Environment tab = today's four env sectors merged; other tabs filter the 114-indicator catalogue by theme group |

Two sub-decisions inside any option: (1) regional-context rows either stay
together in a **Region** tab (honest-geography grouping, current behaviour)
or move into their theme tab with the regional badge doing the honesty work;
(2) on `map.html` the sector row currently filters only environmental
indicators — under a theme taxonomy it should filter the whole catalogue.

## 5. Pros / cons

- **A. Current.** Pro: zero migration, shortest labels, environmental depth
  is visible. Con: Overview is a dumping ground; economy/social/budget have
  no home; every future phase makes it worse. The problem the audit flagged.
- **B. Audit 6, no Overview.** Pro: clean themes, explicit Budget. Con: loses
  the landing panel — composite index and headline context need a home
  (People? above the sector row?); first tab becomes People, so the default
  view changes character.
- **C. Short 6.** Pro: keeps Overview, fits tablet, shortest migration.
  Con: "Services" is vague (health? utilities? market services?);
  Budget hides inside Region again — the phase 9.0/9.1 work stays buried.
- **D. Audit 7.** Pro: Overview landing kept, every theme explicit including
  Budget, fits desktop one line in all five languages. Con: seven tabs swipe
  further on mobile/tablet; longest labels; biggest migration (map-page
  filtering, deep links `?sector=` need aliases for air/land/heat-water/
  housing/regional so old links keep working).

## 6. Recommendation

**Option D** if seven tabs are acceptable: it is the only option that keeps
the Overview landing, gives economy/social/budget first-class homes, and
still satisfies the one-row desktop rule in all five languages (worst case
849px of 1052px). Keep regional-context rows in the **Region** tab (sub-
decision 1) so honest geography stays structural, not just badged; theme
tabs then hold district-measured/aggregated content plus clearly-labelled
national context where it already lives. Preserve old `?sector=` values as
aliases (air/land/heat-water → environment, housing → housing-services,
regional → region) so shared links never break.

If seven tabs feel like too many, **Option C** is the fallback — but rename
"Services" to "Health & housing" (measured width similar) and accept Budget
staying in Region.

**Decision needed from Sobir:** A / B / C / D, plus sub-decisions (1)
regional rows stay in Region vs move to themes, (2) map-page sector row
filters whole catalogue vs environment only. Nothing is implemented until
he chooses; the polish in §1 ships independently either way.
