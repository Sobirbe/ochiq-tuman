"""Phase 11.0: build data/thematic_maps.json and embed it in map.html.

Catalogue = every registry indicator that has a mappable published series:
- 54 district panel indicators (values lazy-loaded in the browser from the
  already-deployed data/SIAT_panel.csv; metadata embedded here),
- 19 environmental indicators (values already embedded via ENV_DASH),
- regional/national context series from the context CSVs (values embedded
  compactly because those files do not deploy yet),
- composite score + 4 domain scores (snapshot, embedded),
- central population projection 2027-2035 (embedded, labelled projection).
Excluded, documented in docs/THEMATIC_MAPS.md: inequality/benchmarking
meta-indicators (they describe other indicators, not a geography series),
composite rank/range, low/high projection scenarios (profile shows bands).
Honest geography is carried in spatial_support and enforced in map.html.
Idempotent: rerunning reproduces the same file and embedded block.
"""
import colorsys
import csv
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
reg = {i["indicator_id"]: i for i in
       json.loads((root / "data/indicator_registry.json").read_text())["indicators"]}
env_ids = [i["id"] for i in
           json.loads((root / "data/environment_dashboard.json").read_text())["indicators"]]

THEMES = {
    "demography": {"uz-Latn": "Demografiya", "uz-Cyrl": "Демография", "kaa": "Demografiya", "ru": "Демография", "en": "Demography"},
    "labour": {"uz-Latn": "Mehnat", "uz-Cyrl": "Меҳнат", "kaa": "Miynet", "ru": "Труд", "en": "Labour"},
    "economy": {"uz-Latn": "Iqtisodiyot", "uz-Cyrl": "Иқтисодиёт", "kaa": "Ekonomika", "ru": "Экономика", "en": "Economy"},
    "education": {"uz-Latn": "Ta’lim", "uz-Cyrl": "Таълим", "kaa": "Bilimlendiriw", "ru": "Образование", "en": "Education"},
    "health": {"uz-Latn": "Sog‘liqni saqlash", "uz-Cyrl": "Соғлиқни сақлаш", "kaa": "Densawlıq", "ru": "Здравоохранение", "en": "Health"},
    "housing": {"uz-Latn": "Uy-joy va kommunal", "uz-Cyrl": "Уй-жой ва коммунал", "kaa": "Úy-jay hám kommunal", "ru": "Жильё и коммунальные услуги", "en": "Housing & utilities"},
    "infrastructure": {"uz-Latn": "Infratuzilma", "uz-Cyrl": "Инфратузилма", "kaa": "Infrastruktura", "ru": "Инфраструктура", "en": "Infrastructure"},
    "environment": {"uz-Latn": "Atrof-muhit", "uz-Cyrl": "Атроф-муҳит", "kaa": "Qorshaǵan ortalıq", "ru": "Окружающая среда", "en": "Environment"},
    "social": {"uz-Latn": "Ijtimoiy soha", "uz-Cyrl": "Ижтимоий соҳа", "kaa": "Sociallıq taraw", "ru": "Социальная сфера", "en": "Social"},
    "public_finance": {"uz-Latn": "Davlat moliyasi", "uz-Cyrl": "Давлат молияси", "kaa": "Mámleketlik finans", "ru": "Государственные финансы", "en": "Public finance"},
    "composite": {"uz-Latn": "Kompozit indeks", "uz-Cyrl": "Композит индекс", "kaa": "Kompozit indeks", "ru": "Композитный индекс", "en": "Composite index"},
}
THEME_ORDER = list(THEMES)
# Diverging centre where a neutral point is meaningful.
CENTRES = {"net_migration": 0, "vegetation_change": 0,
           "industry_volume_index": 100, "grp_growth_regional": 100,
           "agriculture_growth_regional": 100, "income_real_growth_regional": 100,
           "openbudget_fund_utilisation_national": 100}


def palette(n):
    """Deterministic distinct 5-step ramp per indicator (golden-angle hue)."""
    hue = (n * 137.508) % 360 / 360
    steps = [(0.80, 0.42), (0.68, 0.52), (0.55, 0.64), (0.42, 0.80), (0.28, 0.92)]  # lightest step definite, never near-white (Sobir 2026-12-23)
    out = []
    for light, sat in steps:
        r, g, b = colorsys.hls_to_rgb(hue, light, sat)
        out.append("#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255)))
    return out


def meta(iid, kind, years, values=None, period=None):
    r = reg[iid]
    m = {"id": iid, "labels": r["labels"], "theme": r["theme"], "unit": r["unit"],
         "spatial_support": r["spatial_support"], "quality_flag": r["quality_flag"],
         "polarity": r["polarity"], "source": r["source"],
         "source_urls": r["source_urls"], "coverage": r["coverage"],
         "years": years, "period": period or (f"{years[0]}–{years[-1]}" if years else ""),
         "kind": kind}
    if iid in CENTRES:
        m["centre"] = CENTRES[iid]
    if values is not None:
        m["values"] = values
    return m


indicators = []
# Panel district indicators: years from panel, values lazy in browser.
with open(root / "data/SIAT_panel.csv", encoding="utf-8-sig", newline="") as f:
    panel = list(csv.DictReader(f))
panel_ids = [c for c in panel[0] if c not in
             ("district_id", "soato_code", "district_name_uz_lat", "year")]
for iid in panel_ids:
    years = sorted({int(r["year"]) for r in panel if r[iid].strip() != ""})
    indicators.append(meta(iid, "panel", years))

# Regional/national context from context CSVs (full series embedded).
context = {}
for fname in ("economy_context", "social_context", "finance_context",
               "openbudget_context"):
    with open(root / f"data/{fname}.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            context.setdefault(row["indicator_id"], []).append(row)
with open(root / "data/historical_context.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        row = dict(row, geography_code="1700")
        context.setdefault(row["indicator_id"], []).append(row)
for iid, rows in sorted(context.items()):
    periods = sorted({r.get("period") or r["year"] for r in rows})
    years = [int(p) if p.isdigit() else p for p in periods]
    values = {}
    for r in rows:
        p = r.get("period") or r["year"]
        series = values.setdefault(r["geography_code"], [None] * len(periods))
        series[periods.index(p)] = float(r["value"])
    indicators.append(meta(iid, "context", years, values))

# Composite score + domains (snapshot values, no year series).
comp = json.loads((root / "data/composite.json").read_text())
comp_fields = {"composite_development_score": lambda d: d["score"],
               "composite_domain_economy_work": lambda d: d["domains"]["economy_work"],
               "composite_domain_health": lambda d: d["domains"]["health"],
               "composite_domain_housing_utilities": lambda d: d["domains"]["housing_utilities"],
               "composite_domain_environment": lambda d: d["domains"].get("environment")}
for iid, fn in comp_fields.items():
    values = {code: fn(d) for code, d in comp["districts"].items()}
    indicators.append(meta(iid, "snapshot", [], values,
                           period="2024–2025 components"))

# Central population projection (labelled projection, never observed).
proj = {}
with open(root / "data/population_projections.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        if row["scenario"] == "central":
            proj.setdefault(row["soato_code"], {})[int(row["year"])] = float(row["value"])
years = sorted({y for s in proj.values() for y in s})
values = {c: [s.get(y) for y in years] for c, s in proj.items()}
indicators.append(meta("population_projection_central", "context", years, values))

indicators.sort(key=lambda m: (THEME_ORDER.index(m["theme"]), m["id"]))
palettes = {m["id"]: palette(i) for i, m in enumerate(indicators)}
excluded = sorted(set(reg) - {m["id"] for m in indicators} - set(env_ids))
data = {"phase": "11.0 advanced thematic maps",
        "note": "Statistical catalogue for map.html. Panel values lazy-loaded "
                "from data/SIAT_panel.csv; context/composite/projection values "
                "embedded. District colours only for district_measured / "
                "district_aggregated_grid; regional_context colours regions; "
                "national_context is never coloured by district.",
        "themes": THEMES, "theme_order": THEME_ORDER,
        "environment_indicator_ids": env_ids,
        "excluded_registry_ids": excluded,
        "indicators": indicators, "palettes": palettes}
out = root / "data/thematic_maps.json"
out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n",
               encoding="utf-8")

html_path = root / "map.html"
html = html_path.read_text(encoding="utf-8")
block = "/*THEMATIC_START*/const THEMATIC=" + json.dumps(
    data, ensure_ascii=False, separators=(",", ":")) + ";/*THEMATIC_END*/"
if "/*THEMATIC_START*/" in html:
    html = re.sub(r"/\*THEMATIC_START\*/const THEMATIC=.*;/\*THEMATIC_END\*/",
                  lambda _: block, html, flags=re.S)
else:
    html = html.replace("</script>\n<script>\n\"use strict\";",
                        "</script>\n<script>\n" + block + "\n</script>\n<script>\n\"use strict\";", 1)
html_path.write_text(html, encoding="utf-8")
print(f"thematic catalogue: {len(indicators)} statistical + {len(env_ids)} "
      f"environmental indicators; excluded {len(excluded)}: {excluded}")
print(f"data/thematic_maps.json {out.stat().st_size} B; map.html {html_path.stat().st_size} B")
