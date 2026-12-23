# District and region reports

On-demand reports for the chosen district or region (Sobir, 2026-12-23),
generated in the browser from the same published data as the profile —
no pre-generated PDF files and no extra deployed assets.

- **District report (PDF)** button on the district profile (beside the map
  link): two A4 pages — locator maps, headline tiles, composite domain
  scores against region/national means, key indicators compared with
  region/national values and rank, population/wage/PM2.5 trends, districts
  nearest in composite score, methods and citation.
- **Region report (PDF)** button in the Region tab: region map, headline
  tiles, domain means against national, inter-district inequality (Gini,
  region vs national), full district ranking table with domain scores,
  methods and citation.
- Language follows the interface (Uzbek Latin/Cyrillic, Karakalpak,
  Russian, English); numbers and dates are localised. Karakalpak district
  names remain unsourced and fall back to Uzbek Latin, never invented.
- The button opens a preview; **Print / Save as PDF** isolates the report
  in the print stylesheet (A4, one `.rpt-page` per sheet) and sets the
  document title so the saved PDF is named after the district/region.
- Static district pages link to `?soato=<code>&lang=<lang>&report=district`,
  which opens the same preview for that district.
- Honest geography is stated in every report: composite is a relative
  percentile comparison, PM2.5 is satellite-modelled (Namangan combined,
  never split), boundaries are candidate research geometry, missing
  values are never zero.

## Builder dimensions

Territory level (chosen district / its region / national) × year
(latest, or 2010–2026) × sector (all, People, Economy & work, Housing &
services, Environment, Budget, Region context), in the current interface
language. Defaults: district, latest, all sectors.

- Year: indicator values are for the selected year, or the latest
  available year at or before it, with the actual year labelled. Trends
  are truncated at the selected year.
- Composite is computed for 2025 only (components 2025, PM2.5 2024);
  historical reports omit it with a stated note and never fake a
  historical composite. Region ranking before 2025 is by indicator
  values; inter-district Gini for a historical year is computed from the
  panel (population-weighted) and labelled with that year.
- Sector reports show that sector's indicators, domain score where the
  sector maps to a composite domain, benchmarks and trends for the chosen
  territory and year. Regional/national context inside a district report
  is labelled as context, never as a district value; there is no district
  budget series, and the Budget sector says so.
- Deep link: `?soato=<code>&lang=<lang>&report=district&level=<district|region|national>&sector=<sector>&year=<yyyy>`.
