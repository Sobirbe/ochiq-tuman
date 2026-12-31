# Data corrections (2026-12-25 critical review)

Corrections applied on top of the published SIAT series after the
adversarial audit of v1.0.2. Implemented in
`scripts/data_corrections.py` (idempotent; also imported by
`scripts/build_siat_environment.py` so rebuilds cannot reintroduce
the placeholder rows) and guarded in `scripts/check_site.py`.
Missing stays missing, never zero.

## 1. Dwellings code swap (Çilonzor / Yangihayot)

`dwellings_apartment_buildings` for Çilonzor (1726294) was 0 for
2010–2018, while the exact apartment-dwelling counts sat on
Yangihayot (1726292) — a district formed in 2020 — for the same
years. The identity total = apartment + individual houses holds for
every other district-year in the panel, and Çilonzor's
total − individual equals Yangihayot's values exactly (60,014 in
2010; 61,198 in 2018). The nine values were moved back to Çilonzor
and Yangihayot's pre-formation cells nulled. Adjacent Tashkent codes
were audited: no other district breaks the dwellings identity, and
Yangihayot's only other pre-2021 panel values are 2020 investment /
construction (formation year, kept).

## 2. Housing amenities: pre-formation rows and placeholder zeros

The four district amenity shares (gas, sewage, hot water, heating)
were published for all 206 districts in every year, including
district-years before the district legally existed (191 rows,
including non-zero values such as Yangihayot sewage 100% in
2016–2019 and Tuproqqal'a gas 2010–2019) and placeholder zeros
(102 rows: leading zero runs before the first positive value,
interior zeros flanked by positives, one trailing zero after a
>10pp value — e.g. Çilonzor sewage 0% 2016–2020 then 100%,
Xazorasp gas 0% 2010–2019, Zangiota gas 0% in 2020 between 93% and
97%, Ko'kdala heating 0% in 2025 after 30.6%).

Removed in total: gas 139 rows, sewage 53, hot water 62, heating
39. Legal formation years follow `docs/ADMIN_HISTORY.md`; Bandixon's
abolished interval 2011–2019 is treated as pre-formation.

Zeros kept as possibly genuine (checker-allowlisted): Tomdi gas
share 0% in all years (desert district, no gas network reported)
and Norin gas 0% 2022–2025 after a decline to 3.8% in 2021. If
SIAT later confirms these are placeholders, null them and shrink
the allowlist.

Composite, benchmarking, thematic maps, environment dashboard and
inequality were rebuilt from the corrected series (e.g. heating
2025 coverage is now 205 districts, not 206).

## 3. Investment identity (Asaka; 2016 per-capita)

Identity: per-capita (thousand UZS) ≈ total (billion UZS) × 10⁶ /
population.

- Asaka (1703224): total was 0 for 2011–2025 with a positive
  per-capita series. The 15 zero totals are nulled; per-capita kept.
- 2016: median per-capita / (total/population) = 1.307, against
  ~0.97–0.99 in adjacent years. The per-capita-implied national
  total (~64.0 trillion UZS) is about 125% of the published national
  fixed-asset investment for 2016 (51.2 trillion), while the
  district totals sum to ~50.4 trillion (~98%). The 2016
  per-capita series is therefore the inconsistent one: all 2016
  per-capita values are nulled, totals kept. No replacement values
  were derived or invented.
- Other pre-2017 years: both official series are kept. Their
  identity ratios are dispersed (some large-project districts have
  totals far above the per-capita-implied figure, e.g. Olmaliq
  2010), consistent with different coverage of the two SIAT
  calculations (1326 vs 1328) rather than a single correctable
  error. Treat pre-2017 total and per-capita as two official
  series that do not reconcile exactly; do not derive one from the
  other. From 2017 the ratio is ~0.99 for every district (the
  per-capita series is evidently derived with a slightly different
  population denominator), except Zangiota 2017 (1.48; its
  population series breaks in 2018 when Toşkent district split
  off, so the 2017 denominator differs).

## 4. IMRS urban-share caveat

The population-weighted mean of the Atlas p. 52 regional urban
shares is 50.1% (45.6% excluding Tashkent city; weights are this
site's 2026 regional populations), not "about 45%" as previously
stated — the earlier figure silently excluded Tashkent city. The
gap to the Atlas p. 53 text figure of 54.5% is real but smaller.
Fixed in all five languages, the builder, the data file and
`docs/IMRS_CONTEXT.md`.

## 5. Indicator count and IMRS registration

The registry now has 135 indicators: 75 district-measured +
6 district-aggregated grid (= 81 district-level) + 34 regional
context + 18 national context + 2 point/current. The six IMRS/HSE
Atlas series (adaptation rating, flood deaths/losses/affected,
urban share, preliminary census) were registered with honest
spatial support (`scripts/register_imrs_indicators.py`); previously
they were published but unregistered, and the headline "129
indicators for all 206 districts" overstated district coverage.
Headline claims now give the breakdown.

## 6. Namangan combined PM2.5

Namangan city and district share one PM2.5 grid group
(1714401+1714212). Static district pages and the district report
now label the value "Namangan city + district combined" in all
five languages instead of presenting it as a single-district
figure.

## 2026-12-31 — district name forms

The SIAT classifier spellings below were normalised on the site. Search
aliases were updated to the pre-2027 spelling of the new forms.

| SOATO | Before | After |
|---|---|---|
| 1727424 | Yangiyölşahri / Янгийўлшаҳри | Yangiyöl şahri / Янгийўл шаҳри |
| 1703408 | Khanabadcity | Khanabad city |
| 1718406 | Kattaqo'rg'on city | Kattakurgan city |
| 1718406 | Kattaqörğon şahar / Каттақўрғон шаҳар | Kattaqörğon şahri / Каттақўрғон шаҳри |
