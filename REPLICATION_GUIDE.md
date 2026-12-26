# Replication guide
Python: `pandas.read_csv('data/SIAT_panel.csv')` — missing stays NaN; filter `year`, join geography on `soato_code`, exclude `data/geography/comparable_panel.json` break-affected districts for long-run panels.
R: `readr::read_csv("data/SIAT_panel.csv")`. Stata: `import delimited "data/SIAT_panel.csv", clear`.
Fixed effects example (Python/linearmodels or R fixest): wage on unemployment with district+year effects, clustered by district — descriptive association, not causal. Mapping: join `data/boundary_source.geojson` on SOATO; Namangan city+district is one boundary group, never split.
