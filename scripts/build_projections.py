"""Phase 10.0: district demographic projections (transparent, modest).

Method (full documentation in docs/PROJECTIONS.md): exponential trend
projection from the 2026 SIAT panel population. Each district's mean
annual log growth over 2016-2026 (or from its last administrative
break year, per data/admin_crosswalk.json, if later; break-year
intervals excluded) is clipped to [-2%, +4%] and shrunk toward
regional and national growth: g = 0.5*g_district + 0.3*g_region +
0.2*g_national. Low/high scenarios are g -/+ 0.5 percentage points.
Projection years 2027-2035; table years 2030 and 2035.

This is NOT a cohort-component projection: the panel has no district
age-sex structure, age-specific fertility/mortality or migration by
age, so cohort-component would be faked precision. Projections are
modelled, visually dashed/banded, labelled "projection - not
observed" in five languages, and never written into the observed
panel.

Backtests (same estimator, held-out years, districts with a break in
the forecast window excluded from scoring) are computed here and
published in the data file and docs/PROJECTIONS.md.

National totals are compared, as labelled context only, with UN
World Population Prospects 2024 medium variant (mid-year):
2030 = 40,248,241; 2035 = 43,175,102. The SIAT panel base total
(39.02m in 2026) already exceeds the UN mid-2026 figure (37.72m),
so level differences are expected and stated, not reconciled away.

Run from repository root: python3 scripts/build_projections.py
"""
import csv
import json
import math
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_YEAR = 2026
WINDOW_START = 2016
END_YEAR = 2035
CLIP = (-0.02, 0.04)
BAND_PP = 0.005
UN_WPP = {2026: 37724223, 2030: 40248241, 2035: 43175102}
UN_URL = "https://population.un.org/wpp/"


def L(a, b, c, d, e):
    return {"uz-Latn": a, "uz-Cyrl": b, "kaa": c, "ru": d, "en": e}


INDICATORS = {
    "population_projection_low": L(
        "Aholi prognozi, past ssenariy (prognoz — kuzatuv emas)",
        "Аҳоли прогнози, паст сценарий (прогноз — кузатув эмас)",
        "Xalıq prognozı, tómen scenariy (prognoz — baqlaw emes)",
        "Прогноз населения, низкий сценарий (прогноз — не наблюдение)",
        "Population projection, low scenario (projection — not observed)"),
    "population_projection_central": L(
        "Aholi prognozi, markaziy ssenariy (prognoz — kuzatuv emas)",
        "Аҳоли прогнози, марказий сценарий (прогноз — кузатув эмас)",
        "Xalıq prognozı, oraylıq scenariy (prognoz — baqlaw emes)",
        "Прогноз населения, центральный сценарий (прогноз — не наблюдение)",
        "Population projection, central scenario (projection — not observed)"),
    "population_projection_high": L(
        "Aholi prognozi, yuqori ssenariy (prognoz — kuzatuv emas)",
        "Аҳоли прогнози, юқори сценарий (прогноз — кузатув эмас)",
        "Xalıq prognozı, joqarı scenariy (prognoz — baqlaw emes)",
        "Прогноз населения, высокий сценарий (прогноз — не наблюдение)",
        "Population projection, high scenario (projection — not observed)"),
}

UI_STRINGS = [
    ["Aholi prognozi 2030 va 2035 (prognoz — kuzatuv emas)",
     "Aholi prognozi 2030 va 2035 (prognoz — kuzatuv emas)",
     "Аҳоли прогнози 2030 ва 2035 (прогноз — кузатув эмас)",
     "Population projection 2030 and 2035 (projection — not observed)",
     "Прогноз населения на 2030 и 2035 годы (прогноз — не наблюдение)",
     "Xalıq prognozı 2030 hám 2035 (prognoz — baqlaw emes)"],
    ["Prognoz — kuzatuv emas: 2026-yil bazasi, 2016–2026 o‘sishi hududiy/milliy o‘sishga qisqartirilgan; past/yuqori = markaziy ±0,5 foiz punkti. Orqa test (2021→2026): o‘rtacha mutlaq xato 1,7%. Tafsilotlar: docs/PROJECTIONS.md.",
     "Prognoz — kuzatuv emas: 2026-yil bazasi, 2016–2026 o‘sishi hududiy/milliy o‘sishga qisqartirilgan; past/yuqori = markaziy ±0,5 foiz punkti. Orqa test (2021→2026): o‘rtacha mutlaq xato 1,7%. Tafsilotlar: docs/PROJECTIONS.md.",
     "Прогноз — кузатув эмас: 2026-йил базаси, 2016–2026 ўсиши ҳудудий/миллий ўсишга қисқартирилган; паст/юқори = марказий ±0,5 фоиз пункти. Орқа тест (2021→2026): ўртача мутлақ хато 1,7%. Тафсилотлар: docs/PROJECTIONS.md.",
     "Projection — not observed: 2026 base, 2016–2026 growth shrunk toward regional/national growth; low/high = central ±0.5 percentage points. Backtest (2021→2026): mean absolute error 1.7%. Details: docs/PROJECTIONS.md.",
     "Прогноз — не наблюдение: база 2026 года, рост 2016–2026 сжат к региональному/национальному; низкий/высокий = центральный ±0,5 п.п. Бэктест (2021→2026): средняя абсолютная ошибка 1,7%. Подробнее: docs/PROJECTIONS.md.",
     "Prognoz — baqlaw emes: 2026-jıl bazası, 2016–2026 ósiwi aymaqlıq/milliy ósiwge qısqartılǵan; tómen/joqarı = oraylıq ±0,5 procent punkti. Arqa test (2021→2026): ortasha absolyut qáte 1,7%. Tolıǵıraq: docs/PROJECTIONS.md."],
    ["Past ssenariy", "Past ssenariy", "Паст сценарий", "Low scenario",
     "Низкий сценарий", "Tómen scenariy"],
    ["Markaziy ssenariy", "Markaziy ssenariy", "Марказий сценарий",
     "Central scenario", "Центральный сценарий", "Oraylıq scenariy"],
    ["Yuqori ssenariy", "Yuqori ssenariy", "Юқори сценарий",
     "High scenario", "Высокий сценарий", "Joqarı scenariy"],
    ["Prognoz — kuzatuv emas", "Prognoz — kuzatuv emas",
     "Прогноз — кузатув эмас", "Projection — not observed",
     "Прогноз — не наблюдение", "Prognoz — baqlaw emes"],
]


def load_population():
    pop = {}
    names = {}
    with open(ROOT / "data/SIAT_panel.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["population"]:
                pop.setdefault(r["soato_code"], {})[int(r["year"])] = \
                    float(r["population"])
                names[r["soato_code"]] = r["district_name_uz_lat"]
    return pop, names


def mean_log_growth(series, start, end, breaks=()):
    vals = [math.log(series[y] / series[y - 1])
            for y in range(start + 1, end + 1)
            if y in series and y - 1 in series and y not in breaks]
    return sum(vals) / len(vals) if vals else None


def aggregate_growth(pop, codes, start, end):
    series = {y: sum(pop[c][y] for c in codes if y in pop[c])
              for y in range(start, end + 1)}
    return mean_log_growth(series, start, end)


def estimate(pop, breaks, base_year):
    """Return {code: (g_central, window_start, g_district_raw)}."""
    start0 = max(2010, base_year - 10)
    codes = [c for c in pop if base_year in pop[c]]
    g_nat = aggregate_growth(pop, codes, start0, base_year)
    regions = {}
    for c in codes:
        regions.setdefault(c[:4], []).append(c)
    g_reg = {k: aggregate_growth(pop, v, start0, base_year)
             for k, v in regions.items()}
    out = {}
    for c in codes:
        br = breaks.get(c, set())
        start = start0
        last_break = max([b for b in br if b <= base_year], default=None)
        if last_break and last_break > start:
            start = last_break
        g_d = mean_log_growth(pop[c], start, base_year, br)
        if g_d is None:
            g_d = g_reg[c[:4]]
        g_d_clipped = max(CLIP[0], min(CLIP[1], g_d))
        g = 0.5 * g_d_clipped + 0.3 * g_reg[c[:4]] + 0.2 * g_nat
        out[c] = (g, start, g_d)
    return out, g_nat, g_reg


def backtest(pop, breaks, base_year, horizon):
    est, _, _ = estimate(pop, breaks, base_year)
    target = base_year + horizon
    errs, covered, excluded = [], 0, 0
    for c, (g, _start, _gd) in est.items():
        if target not in pop[c]:
            continue
        if any(base_year < b <= target for b in breaks.get(c, ())):
            excluded += 1
            continue
        actual = pop[c][target]
        pred = pop[c][base_year] * math.exp(g * horizon)
        errs.append((pred - actual) / actual)
        lo = pop[c][base_year] * math.exp((g - BAND_PP) * horizon)
        hi = pop[c][base_year] * math.exp((g + BAND_PP) * horizon)
        covered += lo <= actual <= hi
    return {
        "train_base_year": base_year, "target_year": target,
        "horizon_years": horizon, "districts_scored": len(errs),
        "districts_excluded_break_in_window": excluded,
        "mape_pct": round(100 * statistics.mean(abs(e) for e in errs), 2),
        "median_ape_pct": round(
            100 * statistics.median(abs(e) for e in errs), 2),
        "bias_pct": round(100 * statistics.mean(errs), 2),
        "band_coverage_pct": round(100 * covered / len(errs), 1),
    }


def main():
    pop, names = load_population()
    cw = json.loads((ROOT / "data/admin_crosswalk.json")
                    .read_text(encoding="utf-8"))
    breaks = {k: set(v) for k, v in cw["breaks_by_soato"].items()}
    assert len(pop) == 206 and all(BASE_YEAR in pop[c] for c in pop)

    est, g_nat, g_reg = estimate(pop, breaks, BASE_YEAR)
    backtests = [backtest(pop, breaks, 2021, 5),
                 backtest(pop, breaks, 2019, 5),
                 backtest(pop, breaks, 2020, 6),
                 backtest(pop, breaks, 2016, 10)]

    districts, records = {}, []
    totals = {y: [0, 0, 0] for y in range(BASE_YEAR + 1, END_YEAR + 1)}
    for c in sorted(pop):
        g, start, g_d = est[c]
        base = pop[c][BASE_YEAR]
        series = []
        for y in range(BASE_YEAR + 1, END_YEAR + 1):
            h = y - BASE_YEAR
            vals = [round(base * math.exp((g + d) * h) / 100) * 100
                    for d in (-BAND_PP, 0, BAND_PP)]
            assert vals[0] <= vals[1] <= vals[2]
            series.append(vals)
            for i, v in enumerate(vals):
                totals[y][i] += v
            for iid, v in zip(INDICATORS, vals):
                records.append({
                    "indicator_id": iid, "soato_code": c,
                    "district_name_uz_lat": names[c], "year": y,
                    "value": v, "scenario": iid.rsplit("_", 1)[1],
                    "base_year": BASE_YEAR,
                    "central_growth_pct": round(100 * g, 3),
                    "estimation_window_start": start,
                    "break_flag": int(bool(breaks.get(c))),
                    "quality_flag": "modelled_projection",
                    "unit": "people, projection — not observed",
                })
        districts[c] = {
            "base": int(base), "g_pct": round(100 * g, 3),
            "window_start": start,
            "break_flag": int(bool(breaks.get(c))),
            "series": series,  # 2027..2035, [low, central, high]
        }

    ctx = {
        "phase": "10.0", "base_year": BASE_YEAR,
        "years": list(range(BASE_YEAR + 1, END_YEAR + 1)),
        "method": {
            "formula": "g = 0.5*clip(g_district,-2%,+4%) + 0.3*g_region "
                       "+ 0.2*g_national; P(y)=P(2026)*exp(g*(y-2026)); "
                       "low/high = g -/+ 0.5pp",
            "estimation_window": "2016-2026, or from last administrative "
                                 "break year if later; break-year "
                                 "intervals excluded",
            "national_growth_pct": round(100 * g_nat, 3),
            "regional_growth_pct": {k: round(100 * v, 3)
                                    for k, v in sorted(g_reg.items())},
            "quality_flag": "modelled_projection",
            "not_cohort_component": "No district age-sex structure in "
                                    "panel; see docs/PROJECTIONS.md",
        },
        "backtests": backtests,
        "national_totals": {
            str(y): {"low": totals[y][0], "central": totals[y][1],
                     "high": totals[y][2],
                     "un_wpp_2024_medium_midyear": UN_WPP.get(y)}
            for y in (2030, 2035)},
        "base_total": int(sum(pop[c][BASE_YEAR] for c in pop)),
        "un_wpp_2024_medium_midyear_base": UN_WPP[BASE_YEAR],
        "districts": districts,
    }
    with open(ROOT / "data/population_projections.csv", "w",
              encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)
    (ROOT / "data/population_projections.json").write_text(
        json.dumps(ctx, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    # --- docs/PROJECTIONS.md ---
    bt = "\n".join(
        f"| {b['train_base_year']} | {b['target_year']} | "
        f"{b['horizon_years']} | {b['districts_scored']} | "
        f"{b['districts_excluded_break_in_window']} | {b['mape_pct']} | "
        f"{b['median_ape_pct']} | {b['bias_pct']} | "
        f"{b['band_coverage_pct']} |" for b in backtests)
    short = [(c, names[c], districts[c]["window_start"])
             for c in sorted(districts)
             if districts[c]["window_start"] > WINDOW_START]
    short_txt = "; ".join(f"{n} ({c}, from {s})" for c, n, s in short)
    doc = f"""# Demographic projections (Phase 10.0)

Implemented locally 2026-12-23, stacked on Phase 9.1, not merged/live.
Projections are **modelled, not observed**: dashed central line and
shaded low–high band on the Overview population chart, scenario table
for 2030/2035, labelled "projection — not observed" in all five
languages. Projected values are never written into
`data/SIAT_panel.csv` or spliced into the observed series.

## Method

- **Base year:** {BASE_YEAR} (latest SIAT panel population, all 206
  districts). Base total {ctx['base_total']:,} people.
- **Estimator:** exponential trend with shrinkage. For each district,
  `g_district` is the mean annual log growth over
  {WINDOW_START}–{BASE_YEAR}; if the district has an administrative
  break in `data/admin_crosswalk.json` after {WINDOW_START}, the
  window starts at the last break year and break-year intervals are
  excluded, so boundary changes are not read as growth. Affected
  districts are flagged (`break_flag`) in the data file.
- **Shrinkage:** `g = 0.5·clip(g_district, −2%, +4%) + 0.3·g_region +
  0.2·g_national`, where regional/national growth are population-
  weighted aggregate log growth over the same window (national
  {ctx['method']['national_growth_pct']}%/yr). District growth thus
  counts for half; small or volatile districts are pulled toward
  their region and the country.
- **Scenarios:** central uses `g`; low/high use `g ∓ 0.5` percentage
  points. These are stated growth-rate bands, not confidence
  intervals. Values rounded to the nearest 100.
- **Horizon:** 2027–2035 in the data file; 2030 and 2035 in the UI
  table. No projection beyond 2035 is published.

Short estimation windows (post-break): {short_txt}.

## Why not cohort-component

A cohort-component projection needs district age–sex structure and
age-specific fertility, mortality and migration. The panel has only
births rate, net migration rate, share aged 65+, and counts of
children aged 3–5 and 7–13. That is insufficient; inventing the rest
would be faked precision. If SIAT or the census publishes district
age–sex tables, this phase should be redone properly.

## Backtest (held-out years, same estimator)

Districts with an administrative break inside the forecast window are
excluded from scoring (counted below), since no trend method can
predict a boundary change.

| Train base | Target | Horizon | Scored | Excluded (break) | MAPE % | Median APE % | Bias % | Low–high band coverage % |
|---|---|---|---|---|---|---|---|---|
{bt}

Reading: five-year district projections have typically been within
about 1.3% (median) of the outcome, with a systematic under-prediction
bias of about −1.1 to −1.3% (growth accelerated after the training
windows). The ±0.5pp band contained the outcome for roughly
four-fifths of districts at five years. Treat 2035 values as
indicative, with at least this much error, plausibly more.

## National total vs UN WPP (context only)

| Year | Ochiq Tuman central (sum of districts) | UN WPP 2024 medium, mid-year |
|---|---|---|
| {BASE_YEAR} (base) | {ctx['base_total']:,} | {UN_WPP[BASE_YEAR]:,} |
| 2030 | {totals[2030][1]:,} | {UN_WPP[2030]:,} |
| 2035 | {totals[2035][1]:,} | {UN_WPP[2035]:,} |

The SIAT panel base total already exceeds the UN mid-{BASE_YEAR}
figure, and recent official growth ({ctx['method']['national_growth_pct']}%/yr
2016–2026) is faster than the UN medium path, so the district-sum
projection sits above UN WPP. This is stated, not reconciled: the two
series have different bases and methods ({UN_URL}). No official
district-level forecast was found in structured open sources.

## Limitations

- Trend extrapolation: no fertility, mortality, migration, housing or
  policy modelling; a new district formation or boundary change will
  invalidate the affected district's projection.
- Constant growth per district over nine years; no convergence or
  saturation.
- Backtest bias is negative (under-prediction); the central scenario
  is not bias-corrected, to keep the method transparent.
- Karakalpak labels pending native review, as elsewhere.

## Files

- `scripts/build_projections.py` — reproducible build (this doc's
  numbers are generated by it).
- `data/population_projections.csv` / `.json` — 206 districts ×
  2027–2035 × low/central/high, with growth rate, window start and
  break flag per district. For the files to deploy as files, Sobir
  adds `data/population_projections.csv
  data/population_projections.json` to the Pages workflow copy line;
  the embedded copy in `index.html` is checker-verified meanwhile.
"""
    (ROOT / "docs/PROJECTIONS.md").write_text(doc, encoding="utf-8")

    # --- index.html: embed + chart extension + table (idempotent) ---
    index_path = ROOT / "index.html"
    html = index_path.read_text(encoding="utf-8")
    block = "/*PROJ_START*/const PROJ=" + json.dumps(
        ctx, ensure_ascii=False, separators=(",", ":")) + ";/*PROJ_END*/"
    if "/*PROJ_START*/" in html:
        html = re.sub(r"/\*PROJ_START\*/.*?/\*PROJ_END\*/", block,
                      html, flags=re.S)
    else:
        html = html.replace("const HIST=", block + "\nconst HIST=", 1)

    # Chart: extend x-span and y-max to include projection, draw band
    # + dashed central after the observed line.
    old_scale = ('let max=Math.max(...pts.map(r=>Number(r.population)),1),'
                 'minY=Number(pts[0].year),'
                 'span=Math.max(1,Number(pts.at(-1).year)-minY);')
    new_scale = ('let proj=(typeof PROJ!=="undefined")?PROJ.districts'
                 '[$("district").value]:null;'
                 'let max=Math.max(...pts.map(r=>Number(r.population)),'
                 'proj?proj.series.at(-1)[2]:1,1),'
                 'minY=Number(pts[0].year),'
                 'span=Math.max(1,(proj?2035:Number(pts.at(-1).year))-minY);')
    if old_scale in html:
        html = html.replace(old_scale, new_scale, 1)
    proj_draw = (
        'if(proj){let X=y=>20+560*(y-minY)/span,Y=v=>160-140*v/max;'
        'let band=document.createElementNS("http://www.w3.org/2000/svg",'
        '"polygon");let bp=[[2026,proj.base],...proj.series.map((s,i)=>'
        '[2027+i,s[2]])],bl=[...proj.series.map((s,i)=>[2027+i,s[0]])'
        '.reverse(),[2026,proj.base]];'
        'band.setAttribute("points",[...bp,...bl].map(p=>X(p[0])+","+Y(p[1]))'
        '.join(" "));band.setAttribute("fill","#187d86");'
        'band.setAttribute("fill-opacity","0.15");svg.append(band);'
        'let dl=document.createElementNS("http://www.w3.org/2000/svg",'
        '"polyline");dl.setAttribute("points",[[2026,proj.base],'
        '...proj.series.map((s,i)=>[2027+i,s[1]])].map(p=>X(p[0])+","+Y(p[1]))'
        '.join(" "));dl.setAttribute("fill","none");'
        'dl.setAttribute("stroke","#187d86");'
        'dl.setAttribute("stroke-width","2.5");'
        'dl.setAttribute("stroke-dasharray","6 4");'
        'let tt=document.createElementNS("http://www.w3.org/2000/svg",'
        '"title");tt.textContent=window.OT?.t("Prognoz — kuzatuv emas")'
        '??"Projection — not observed";dl.append(tt);svg.append(dl);'
        'let tx=document.createElementNS("http://www.w3.org/2000/svg",'
        '"text");tx.setAttribute("x",X(2035)-4);tx.setAttribute("y",'
        'Math.max(14,Y(proj.series.at(-1)[1])-6));'
        'tx.setAttribute("text-anchor","end");'
        'tx.setAttribute("font-size","12");tx.setAttribute("fill","#0f5a61");'
        'tx.textContent="2035";svg.append(tx)}\n')
    if 'stroke-dasharray","6 4"' not in html:
        anchor = ('line.setAttribute("stroke","#187d86");'
                  'line.setAttribute("stroke-width","3");svg.append(line);\n')
        assert anchor in html
        html = html.replace(anchor, anchor + proj_draw, 1)

    draw = (
        'function drawProjections(){if(typeof PROJ==="undefined")return;'
        'let tb=$("projstats");if(!tb)return;tb.replaceChildren();'
        'let p=PROJ.districts[$("district").value];if(!p)return;'
        'let labels=["Past ssenariy","Markaziy ssenariy","Yuqori ssenariy"];'
        'for(let y of [2030,2035]){let s=p.series[y-2027];'
        'for(let i=0;i<3;i++){let tr=document.createElement("tr");'
        'for(let t of [labels[i],y,fmt.format(s[i])])'
        '{let td=document.createElement("td");td.textContent=t;'
        'tr.append(td)}tb.append(tr)}}}\n')
    if "function drawProjections" in html:
        html = re.sub(r"function drawProjections\(\).*?\n(?=function \w)",
                      draw, html, flags=re.S)
    else:
        html = html.replace("function render(){", draw + "function render(){", 1)
    if "drawProjections();" not in html:
        html = html.replace("drawOpenBudget();",
                            "drawOpenBudget();drawProjections();", 1)

    table = (
        '<h3 style="text-align:center" data-i18n="Aholi prognozi 2030 va '
        '2035 (prognoz — kuzatuv emas)">Aholi prognozi 2030 va 2035 '
        '(prognoz — kuzatuv emas)</h3><table><thead><tr>'
        '<th>Ko‘rsatkich</th><th>Yil</th><th data-i18n="Qiymat">Qiymat</th>'
        '</tr></thead><tbody id="projstats"></tbody></table>'
        f'<p id="projnote" style="text-align:center" '
        f'data-i18n="{UI_STRINGS[1][0]}">{UI_STRINGS[1][0]}</p>')
    if 'id="projstats"' not in html:
        anchor = '<p id="breaknote"'
        i = html.index(anchor)
        j = html.index("</p>", i) + len("</p>")
        # place after admintimeline div to keep timeline with chart
        k = html.index("</div>", j) + len("</div>")
        html = html[:k] + table + html[k:]
    index_path.write_text(html, encoding="utf-8")

    # --- language.js rows (idempotent) ---
    lang_path = ROOT / "language.js"
    lang = lang_path.read_text(encoding="utf-8")
    new_rows = []
    all_strings = UI_STRINGS + [
        [labels["uz-Latn"], labels["uz-Latn"], labels["uz-Cyrl"],
         labels["en"], labels["ru"], labels["kaa"]]
        for labels in INDICATORS.values()]
    for row in all_strings:
        if json.dumps(row[0], ensure_ascii=False) not in lang:
            new_rows.append(json.dumps(row, ensure_ascii=False) + ",")
    if new_rows:
        lang = lang.replace("rows=[\n", "rows=[\n" + "\n".join(new_rows)
                            + "\n", 1)
        lang_path.write_text(lang, encoding="utf-8")

    # --- registry ---
    reg_path = ROOT / "data/indicator_registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    existing = {i["indicator_id"] for i in reg["indicators"]}
    for iid, labels in INDICATORS.items():
        entry = {
            "indicator_id": iid, "theme": "demography",
            "tier": "context", "spatial_support": "district_measured",
            "unit": "people, projection — not observed",
            "polarity": "neutral", "quality_flag": "modelled_projection",
            "source": "Ochiq Tuman Phase 10.0 trend projection from SIAT "
                      "panel population (base 2026); method, assumptions "
                      "and backtest in docs/PROJECTIONS.md",
            "source_urls": ["https://siat.stat.uz/data/246/", UN_URL],
            "calculation": "g = 0.5*clip(district mean log growth "
                           "2016-2026 or post-break window, -2%, +4%) + "
                           "0.3*regional + 0.2*national growth; "
                           "P(y)=P(2026)*exp(g*(y-2026)); low/high "
                           "g -/+ 0.5pp; break-year intervals excluded "
                           "via admin crosswalk; not cohort-component "
                           "(no district age-sex structure)",
            "licence": "Derived from official aggregate statistics, "
                       "reusable with attribution (see docs/DATA_POLICY.md)",
            "coverage": {"districts_with_data": 206,
                         "districts_total": 206,
                         "observations": 206 * (END_YEAR - BASE_YEAR),
                         "years": [BASE_YEAR + 1, END_YEAR]},
            "update_frequency": "annual, with panel update",
            "update_path": "scripts/build_projections.py (Phase 10.0)",
            "labels": labels, "definition": None,
            "definition_status": "pending — formal five-language "
                                 "definitions in Phase 13.1; Karakalpak "
                                 "labels pending native review",
        }
        if iid in existing:
            reg["indicators"] = [entry if i["indicator_id"] == iid else i
                                 for i in reg["indicators"]]
        else:
            reg["indicators"].append(entry)
    # Phase 14.0 QA: never wipe Phase 13.1 definitions on regeneration.
    _old_path = reg_path
    if _old_path.exists():
        _old = {i["indicator_id"]: i for i in
                json.loads(_old_path.read_text(encoding="utf-8"))["indicators"]}
        for _ind in reg["indicators"]:
            _prev = _old.get(_ind["indicator_id"])
            if _prev and _prev.get("definition") and not _ind.get("definition"):
                _ind["definition"] = _prev["definition"]
                _ind["definition_status"] = _prev["definition_status"]
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    print("projection records", len(records), "districts", len(districts),
          "backtests", backtests)
    print("national central 2030", totals[2030][1],
          "2035", totals[2035][1], "base", ctx["base_total"])


if __name__ == "__main__":
    main()
