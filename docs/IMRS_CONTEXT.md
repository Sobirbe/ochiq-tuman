# IMRS/HSE Atlas context panels (pp. 28, 52–54)

Added in 1.0.2 from the IMRS/HSE Atlas *Impact of changing
water-climate conditions on the economic development of Uzbekistan*
(2026). Three panels, each labelled at the geography the data actually
cover; none is a district value and none ranks districts.

## Census and population outlook — People tab (`#imrs-population`)

National context. The Atlas (p. 53) reports **preliminary 2026 census
results: population exceeded 39 million**, and cites an **IMRS
forecast crossing 50 million no later than 2050** (regional chart,
p. 54). Shown beside this site's own figures, not replacing them:

| Figure | Value |
|---|---|
| Preliminary 2026 census (Atlas p. 53) | over 39 million |
| This site's 2026 base (district panel sum) | 39,023,600 |
| This site's projection, 2030 (central) | 42,134,000 |
| This site's projection, 2035 (central) | 46,381,300 |
| IMRS forecast cited in the Atlas | 50 million by 2050 |

Why they differ: the census figure is preliminary and the Atlas
publishes no district breakdown, so the panel base stays; the close
agreement (over 39m vs 39.02m) supports the base rather than
overturning it. This site's projection is a short-horizon exponential
extrapolation of 2016–2026 growth (national ≈1.9%/yr, shrunk toward
regional/national growth; `docs/PROJECTIONS.md`), with no
fertility/mortality/migration cohort model — extended unchanged to
2050 it would overshoot the IMRS figure by a wide margin, because it
assumes recent growth persists. The IMRS forecast to 2050 implies
slower later growth; the Atlas pages photographed for this site do
not publish its method or a data table, and the p. 54 regional chart
endpoints can only be read approximately, so **no regional forecast
numbers are published here** — they would be invented precision. The
IMRS forecast table should be requested before any regional use.

## Flood losses by region — Environment tab (`#imrs-flood`)

Regional context, 14 regions: expected average annual flood deaths,
monetary losses (US$ million/year) and people affected, transcribed
from Atlas p. 28, whose source is *Country Risk Profile: Uzbekistan*
(CAREC Program, Manila, 2022). Totals: **219 deaths/year** (matching
the Atlas p. 27 text), **about $398.6m/year** losses, 220,059 people affected/year. Highest: Karakalpakstan (32 deaths,
$65.2m, 32,224 affected), Andijan, Khorezm. These are modelled
expected annual averages from a risk profile, not observed counts in
any single year, and not district values: districts are never ranked
by them. Do not conflate the $398.6m average-annual framing with the
Atlas p. 27 "ordinary floods ≈1% of GDP" framing — different
return-period basis.

## Urban population share by region — Region tab (`#imrs-urban`)

Regional context, as printed on Atlas p. 52 (year not stated there):
Fergana 56.8%, Namangan 54.4%, Andijan 52.2%, Tashkent region 50.0%,
Navoi 49.3%, Karakalpakstan 48.8%, Jizzakh 47.0%, Syrdarya 43.0%,
Kashkadarya 42.7%, Bukhara 36.9%, Samarkand 36.5%, Surkhandarya
36.1%, Khorezm 33.0%, Tashkent city 100%.

**Internal inconsistency in the Atlas, stated on the site:** the
population-weighted mean of these regional shares is 50.1%
(45.6% excluding Tashkent city; weights are this site's 2026
regional populations), against 54.5% urbanisation in the Atlas
p. 53 text. That is either
an error in the book or a different year/definition; verify against
SIAT before citing either figure, and do not derive a national share
from the regional table.

## Data files and deployment

`scripts/build_imrs_context.py` generates `data/imrs_context.json`
and `data/imrs_context.csv` and embeds a compact copy in
`index.html`, so the panels work before the Pages workflow copy list
carries the files. Pending workflow line for the maintainer (add
alongside the existing `cp` lines, do not replace them) — combined
with the still-pending 1.0.1 line:

```bash
cp data/imrs_rating.json data/imrs_rating.csv data/imrs_context.json data/imrs_context.csv _site/data/
```

Until then the catalogue marks both datasets pending-deploy and the
panels link the raw GitHub copies. Guards in `scripts/check_site.py`
pin the 14 regions, the 219 / $398.6m totals, Karakalpakstan's row,
the Fergana/Khorezm urban endpoints, and embedded-vs-JSON equality.
