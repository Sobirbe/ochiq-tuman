# Open Budget inventory (Phase 9.1)

Generated alongside `scripts/build_open_budget.py`. Sources checked
2026-12-23. Proposals, votes, winners, allocations and execution are
kept distinct throughout; nothing published here is execution.

## Access finding: project-level data is not openly retrievable

- **openbudget.uz** is the natural district/mahalla source (every
  proposal, vote count, winner, allocated sum and implementation
  status by project). Automated access from this environment is
  blocked: `robots.txt` returns HTTP 403 and the homepage redirects
  to a bot check (re-verified 2026-12-23, two requests total). No
  documented public API, bulk download or export was found in portal
  documentation, MEF pages or search. Nothing was scraped, no access
  control was bypassed, and no undocumented or authenticated
  endpoint was used.
- **data.egov.uz**: no participatory-budgeting project dataset found;
  the MEF release calendar lists budget-execution aggregates, not
  Open Budget projects.
- **Kengash decisions** (gov.uz / e-qaror) publish each district's
  winning list per season as individual documents with project IDs,
  votes and allocated sums (e.g. Yangiobod district, 2025 season 1:
  65 proposals, 52 admitted, 6 winners, Citizens' Initiative Fund
  8,954 million UZS). Assembling 206 districts × seasons from PDFs
  is the document layer, not a panel; catalogued, not assembled.
- **Official aggregates** exist in MEF/UzA reporting and
  parliamentary budget-execution documents (e.g. 2026 season 1:
  2,192 winning projects, ~3.2 trillion UZS allocated; 2026 full
  year reported as 44k+ proposals, 20m+ votes, 4,800+ winners,
  6.5 trillion UZS), but as rounded press figures, not a maintained
  machine-readable series.

## Published (admission test passed, labelled secondary compilation)

Source: Murtozaeva (2026), "Institutional Development of
Uzbekistan's System for Financing Projects Shaped on the Basis of
Public Opinion…", American Journal of Social and Humanitarian
Research 7(10), 94–102 (CC BY 4.0), Tables 2–3, compiled there from
openbudget.uz portal statistics and MEF data:
https://www.globalresearchnetwork.us/index.php/ajshr/article/download/5720/5129

Cross-checks: annual funds-formed sums reproduce the source's own
totals (2023: 4,307.3; 2024: 5,645.0; 2025: 6,697.6 billion UZS);
2025 season 2 proposals (22,263) match contemporaneous press
reporting of the voting stage; 2026 season 1 winners (2,192) and
regional funds total (3,274.2 billion UZS; rows sum to 3,274.1,
rounding) match parliamentary budget-execution reporting
(~3.2 trillion UZS). Quality flag in the registry is `secondary`:
a scholarly compilation of official portal statistics, not a direct
official download. Replace with portal/MEF data when access opens.

National context by season, 2023-1 to 2025-2 (Overview;
`data/openbudget_context.csv`): proposals submitted, proposals
rejected at moderation, winning projects, funds formed for the
season and winning projects' total value (billion UZS, current
prices — an allocation, not execution), and derived fund
utilisation. 2024 season 2 utilisation exceeds 100% in the source
(winning value 2,330.5 > funds formed 2,271.7 billion UZS),
consistent with supplementary allocations; flagged, not smoothed.
Votes by season are not in the compilation and are not published
(the source's engagement percentages have no stated denominator and
are also not published). Earlier regimes (2019 pilot: 52,634
proposals, 87,755 votes, 174.2 billion UZS allocated; 2022 funds
1,739.1 billion UZS) are catalogued here only, not spliced into the
season series.

Regional context, 2026 season 1 (Region sector): funds allocated by
region (billion UZS, current prices) and per capita (UZS; population
base as stated in the source). Regional values are never district
values. District/mahalla winners, votes and execution status remain
a documented gap.

| Indicator | Geography | Periods | Unit |
|---|---|---|---|
| openbudget_proposals_national | national | 2023-1..2025-2 | proposals per season |
| openbudget_rejected_national | national | 2023-1..2025-2 | proposals per season |
| openbudget_winners_national | national | 2023-1..2025-2 | projects per season |
| openbudget_funds_formed_national | national | 2023-1..2025-2 | billion UZS, current prices, per season |
| openbudget_winning_value_national | national | 2023-1..2025-2 | billion UZS, current prices, allocated not executed |
| openbudget_fund_utilisation_national | national | 2023-1..2025-2 | % of funds formed, derived |
| openbudget_funds_regional | regional | 2026-1 | billion UZS, current prices, allocated |
| openbudget_funds_pc_regional | regional | 2026-1 | UZS per capita, current prices, allocated |

Workflow note: `data/openbudget_context.csv` and
`data/openbudget_context.json` (like `data/finance_context.*`,
`data/social_context.*`, `data/economy_context.*`) deploy as files
only once added to the Pages workflow copy line; embedded copies are
used meanwhile, checker-verified.

## Sobir-side next steps (exact)

1. Browser check (5 minutes, logged out): open openbudget.uz,
   look for a statistics/export/download section or per-season
   results archive; note any CSV/XLSX export or public API docs URL.
2. If none: send the MEF data request below (adjust sender details).
3. With a project-level export, district/mahalla winners, votes,
   allocated sums and execution status can be published per season
   with SOATO mapping; proposals/votes/winners/allocations/execution
   kept as separate fields, never merged into one "funding" number.

## Draft MEF data request (Uzbek, for Sobir to send)

> O‘zbekiston Respublikasi Iqtisodiyot va moliya vazirligiga
>
> "Ochiq byudjet" axborot portali (openbudget.uz) tashabbusli byudjet
> jarayonlari bo‘yicha ochiq ma’lumotlar to‘plamini taqdim etish
> to‘g‘risida so‘rov.
>
> Ochiq Tuman (sobirbe.github.io/ochiq-tuman) — O‘zbekiston
> tumanlari bo‘yicha ochiq ma’lumotlar platformasi — uchun
> tashabbusli byudjet jarayonlarining mavsumlar kesimidagi
> (2021-yildan boshlab) quyidagi ma’lumotlarini mashina o‘qiy
> oladigan formatda (CSV/XLSX yoki API) taqdim etishingizni
> so‘raymiz: har bir taklif bo‘yicha — taklif ID raqami, hudud va
> tuman (SOATO kodi), mahalla, mavsum, yo‘nalish, dastlabki qiymat,
> to‘plangan ovozlar soni, g‘olib deb topilganligi, ajratilgan
> mablag‘, moliyalashtirish manbasi hamda amalga oshirish holati
> (boshlanmagan / jarayonda / yakunlangan) va sarflangan mablag‘.
> Shuningdek, portal statistikasi (mavsumlar bo‘yicha takliflar,
> ovozlar, g‘oliblar va ajratilgan mablag‘lar) uchun ochiq API yoki
> muntazam yangilanadigan eksport mavjud bo‘lsa, uning manzilini
> ko‘rsatishingizni so‘raymiz. Ma’lumotlar manba ko‘rsatilgan holda
> ochiq litsenziya asosida qayta e’lon qilinadi.
