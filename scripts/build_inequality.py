"""Phase 10.1: regional/district inequality, concentration, convergence.

Computed only from already-published district data (SIAT panel +
Phase 7.1 district housing-amenity shares in environment_official.csv).
For each indicator and year, nationally and within each region:
unweighted and population-weighted CV and Gini, p90/p10, max/min with
district names, top-decile share, and (nationally) population-weighted
Theil T decomposed into between-region and within-region parts.
Sigma-convergence = trend in weighted Gini/CV; beta-convergence = OLS
of annualised log growth on log initial level (districts with an
administrative break in the window excluded in the headline estimate,
included as sensitivity).

District inequality is NOT household inequality: these are disparities
between district averages/totals, stated prominently in the UI in five
languages. Nominal series (wage, retail/services per capita, industry
and investment per capita) are used only in within-year ratios, which
are scale-free; beta-convergence on nominal growth is flagged, since a
common price change shifts the intercept, not district rankings, but
regional price differences are not controlled.

Run from repository root: python3 scripts/build_inequality.py
"""
import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def L(a, b, c, d, e):
    return {"uz-Latn": a, "uz-Cyrl": b, "kaa": c, "ru": d, "en": e}


# id, unit, nominal, short Uzbek label (UI key, translated in language.js)
BASE = [
    ("population", "people", False, "Aholi soni"),
    ("wage", "UZS, current prices", True, "Oylik ish haqi (so‘m)"),
    ("retail_pc", "UZS per capita, current prices", True,
     "Chakana savdo (jon boshiga, so‘m)"),
    ("services_pc", "UZS per capita, current prices", True,
     "Xizmatlar (jon boshiga, so‘m)"),
    ("industry_pc", "thousand UZS per capita, current prices (derived: "
     "industry_output / population)", True,
     "Sanoat mahsuloti jon boshiga (ming so‘m, joriy narxlarda)"),
    ("investment_fixed_assets_pc",
     "thousand UZS per capita, current prices", True,
     "Investitsiyalar jon boshiga (ming so‘m, joriy narxlarda)"),
    ("doctors_rate", "per 10,000", False, "Shifokorlar (10000 kishiga)"),
    ("beds_rate", "per 10,000", False,
     "Shifoxona o‘rinlari (10000 kishiga)"),
    ("water_share", "%", False, "Suv ta’minoti (%)"),
    ("sewage_share", "%", False, "Kanalizatsiya bor uylar (%)"),
    ("gas_share", "%", False, "Tabiiy gaz bor uylar (%)"),
    ("unemployment", "%", False, "Ishsizlik (%)"),
    ("enterprises_rate", "per 1,000", False,
     "Faol korxonalar (1000 kishiga)"),
]
ENV_IDS = {"sewage_share", "gas_share"}

REGISTRY = {
    "inequality_gini_weighted": L(
        "Tumanlararo Jini koeffitsiyenti (aholi bilan vaznlangan)",
        "Туманлараро Жини коэффициенти (аҳоли билан вазнланган)",
        "Rayonlar ara Djini koeffitsienti (xalıq penen salmaqlanǵan)",
        "Коэффициент Джини между районами (взвешен по населению)",
        "Inter-district Gini coefficient (population-weighted)"),
    "inequality_cv_weighted": L(
        "Tumanlararo variatsiya koeffitsiyenti (aholi bilan vaznlangan)",
        "Туманлараро вариация коэффициенти (аҳоли билан вазнланган)",
        "Rayonlar ara variatsiya koeffitsienti (xalıq penen salmaqlanǵan)",
        "Коэффициент вариации между районами (взвешен по населению)",
        "Inter-district coefficient of variation (population-weighted)"),
    "inequality_p90_p10": L(
        "Tumanlararo p90/p10 nisbati",
        "Туманлараро p90/p10 нисбати",
        "Rayonlar ara p90/p10 qatnas",
        "Соотношение p90/p10 между районами",
        "Inter-district p90/p10 ratio"),
    "inequality_theil_between_share": L(
        "Teyl indeksida hududlararo ulush (%)",
        "Тейл индексида ҳудудлараро улуш (%)",
        "Teyl indeksinde aymaqlar ara úles (%)",
        "Межрегиональная доля в индексе Тейла (%)",
        "Between-region share of the Theil index (%)"),
    "inequality_beta_convergence": L(
        "Beta-konvergensiya qiyaligi (log o‘sish ~ log boshlang‘ich daraja)",
        "Бета-конвергенция қиялиги (log ўсиш ~ log бошланғич даража)",
        "Beta-konvergentsiya qıyalıǵı (log ósiw ~ log baslanǵısh dáreje)",
        "Наклон бета-конвергенции (лог рост ~ лог начальный уровень)",
        "Beta-convergence slope (log growth ~ log initial level)"),
}

NOTE_UZ = ("Tumanlararo tengsizlik — uy xo‘jaliklari tengsizligi emas: "
           "bu tuman o‘rtachalari/jamilari orasidagi farq. Jini va "
           "variatsiya aholi bilan vaznlangan; nominal ko‘rsatkichlar "
           "faqat yil ichidagi nisbatlarda. Tafsilotlar: "
           "docs/INEQUALITY.md.")
UI_STRINGS = [
    ["Tumanlararo tengsizlik: hudud va mamlakat",
     "Tumanlararo tengsizlik: hudud va mamlakat",
     "Туманлараро тенгсизлик: ҳудуд ва мамлакат",
     "Inter-district inequality: region and country",
     "Неравенство между районами: регион и страна",
     "Rayonlar ara teńsizlik: aymaq hám mámleket"],
    [NOTE_UZ, NOTE_UZ,
     "Туманлараро тенгсизлик — уй хўжаликлари тенгсизлиги эмас: бу "
     "туман ўртачалари/жамилари орасидаги фарқ. Жини ва вариация аҳоли "
     "билан вазнланган; номинал кўрсаткичлар фақат йил ичидаги "
     "нисбатларда. Тафсилотлар: docs/INEQUALITY.md.",
     "Inter-district inequality is not household inequality: these are "
     "gaps between district averages/totals. Gini and CV are "
     "population-weighted; nominal indicators enter only as "
     "within-year ratios. Details: docs/INEQUALITY.md.",
     "Неравенство между районами — не неравенство домохозяйств: это "
     "разрывы между районными средними/итогами. Джини и вариация "
     "взвешены по населению; номинальные показатели — только как "
     "внутригодовые соотношения. Подробнее: docs/INEQUALITY.md.",
     "Rayonlar ara teńsizlik — úy xojalıqları teńsizligi emes: bul "
     "rayon ortashaları/jámleri arasındaǵı parıq. Djini hám variatsiya "
     "xalıq penen salmaqlanǵan; nominal kórsetkishler tek jıl ishindegi "
     "qatnaslarda. Tolıǵıraq: docs/INEQUALITY.md."],
    ["Hudud Jini", "Hudud Jini", "Ҳудуд Жини", "Region Gini",
     "Джини региона", "Aymaq Djini"],
    ["Mamlakat Jini", "Mamlakat Jini", "Мамлакат Жини", "Country Gini",
     "Джини страны", "Mámleket Djini"],
    ["Hududlararo Teyl ulushi (%)", "Hududlararo Teyl ulushi (%)",
     "Ҳудудлараро Тейл улуши (%)", "Between-region Theil share (%)",
     "Межрегиональная доля Тейла (%)", "Aymaqlar ara Teyl úlesi (%)"],
    ["Ish haqi bo‘yicha tumanlararo Jini (aholi bilan vaznlangan)",
     "Ish haqi bo‘yicha tumanlararo Jini (aholi bilan vaznlangan)",
     "Иш ҳақи бўйича туманлараро Жини (аҳоли билан вазнланган)",
     "Inter-district wage Gini (population-weighted)",
     "Джини заработной платы между районами (взвешен по населению)",
     "Miynet haqı boyınsha rayonlar ara Djini (xalıq penen "
     "salmaqlanǵan)"],
    ["Sanoat mahsuloti jon boshiga (ming so‘m, joriy narxlarda)",
     "Sanoat mahsuloti jon boshiga (ming so‘m, joriy narxlarda)",
     "Саноат маҳсулоти жон бошига (минг сўм, жорий нархларда)",
     "Industrial output per capita (thousand UZS, current prices)",
     "Промышленная продукция на душу населения (тыс. сум, текущие "
     "цены)",
     "Sanaat ónimi jan basına (mıń som, házirgi bahalarda)"],
    ["Kanalizatsiya bor uylar (%)", "Kanalizatsiya bor uylar (%)",
     "Канализация бор уйлар (%)",
     "Dwellings with sewerage (%)",
     "Жилища с канализацией (%)",
     "Kanalizatsiya bar úyler (%)"],
    ["Tabiiy gaz bor uylar (%)", "Tabiiy gaz bor uylar (%)",
     "Табиий газ бор уйлар (%)",
     "Dwellings with natural gas (%)",
     "Жилища с природным газом (%)",
     "Tábiyiy gaz bar úyler (%)"],
]


def quantile(sorted_vals, q):
    if not sorted_vals:
        return None
    pos = q * (len(sorted_vals) - 1)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def gini(pairs):
    """pairs: [(x, w)]; population-weighted Gini, x >= 0."""
    pairs = sorted(pairs)
    W = sum(w for _, w in pairs)
    S = sum(x * w for x, w in pairs)
    if W <= 0 or S <= 0:
        return None
    cum, num = 0.0, 0.0
    for x, w in pairs:
        cum += w
        num += w * x * (2 * cum - w)
    return num / (W * S) - 1


def cv(pairs):
    W = sum(w for _, w in pairs)
    if W <= 0:
        return None
    mu = sum(x * w for x, w in pairs) / W
    if mu <= 0:
        return None
    var = sum(w * (x - mu) ** 2 for x, w in pairs) / W
    return math.sqrt(var) / mu


def theil(pairs):
    """Population-weighted Theil T; x=0 term is 0 by continuity."""
    W = sum(w for _, w in pairs)
    if W <= 0:
        return None
    mu = sum(x * w for x, w in pairs) / W
    if mu <= 0:
        return None
    return sum((w / W) * (x / mu) * math.log(x / mu)
               for x, w in pairs if x > 0)


def metrics(items):
    """items: [(code, name, x, pop)]."""
    xs = sorted(x for _, _, x, _ in items)
    unw = [(x, 1.0) for _, _, x, _ in items]
    wtd = [(x, p) for _, _, x, p in items if p and p > 0]
    p10, p90 = quantile(xs, 0.1), quantile(xs, 0.9)
    lo = min(items, key=lambda t: t[2])
    hi = max(items, key=lambda t: t[2])
    k = max(1, math.ceil(0.1 * len(items)))
    top = sum(sorted(xs, reverse=True)[:k])
    total = sum(xs)
    r6 = lambda v: None if v is None else round(v, 6)
    return {
        "n_districts": len(items),
        "mean_unweighted": round(sum(xs) / len(xs), 4),
        "mean_population_weighted": (
            round(sum(x * p for _, _, x, p in items if p) /
                  sum(p for _, _, _, p in items if p), 4)
            if wtd else None),
        "cv_unweighted": r6(cv(unw)),
        "cv_weighted": r6(cv(wtd)),
        "gini_unweighted": r6(gini(unw)),
        "gini_weighted": r6(gini(wtd)),
        "p10": round(p10, 4), "p90": round(p90, 4),
        "p90_p10": r6(p90 / p10) if p10 and p10 > 0 else None,
        "min_value": lo[2], "min_district": lo[1], "min_soato": lo[0],
        "max_value": hi[2], "max_district": hi[1], "max_soato": hi[0],
        "max_min": r6(hi[2] / lo[2]) if lo[2] > 0 else None,
        "top_decile_share_pct": round(100 * top / total, 3) if total > 0
        else None,
        "theil_weighted": r6(theil(wtd)),
    }


def ols(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0 or n < 3:
        return None
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    inter = my - slope * mx
    resid = [y - (inter + slope * x) for x, y in zip(xs, ys)]
    s2 = sum(r * r for r in resid) / (n - 2)
    se = math.sqrt(s2 / sxx)
    syy = sum((y - my) ** 2 for y in ys)
    r2 = 1 - sum(r * r for r in resid) / syy if syy > 0 else None
    return {"slope": round(slope, 6), "se": round(se, 6),
            "t": round(slope / se, 3) if se > 0 else None,
            "r2": round(r2, 4) if r2 is not None else None, "n": n,
            "intercept": round(inter, 6)}


def main():
    panel = list(csv.DictReader(
        open(ROOT / "data/SIAT_panel.csv", encoding="utf-8")))
    names = {r["soato_code"]: r["district_name_uz_lat"] for r in panel}
    pop = {(r["soato_code"], int(r["year"])): float(r["population"])
           for r in panel if r["population"]}
    # values[indicator][year][code] = x
    values = {iid: {} for iid, *_ in BASE}
    for r in panel:
        code, year = r["soato_code"], int(r["year"])
        for iid, *_ in BASE:
            if iid in ENV_IDS:
                continue
            if iid == "industry_pc":
                if r["industry_output"] and r["population"]:
                    values[iid].setdefault(year, {})[code] = round(
                        float(r["industry_output"]) * 1e6 /
                        float(r["population"]), 4)
            elif r.get(iid):
                values[iid].setdefault(year, {})[code] = float(r[iid])
    for r in csv.DictReader(
            open(ROOT / "data/environment_official.csv", encoding="utf-8")):
        if r["indicator_id"] in ENV_IDS and \
                r["spatial_support"] == "district_measured":
            values[r["indicator_id"]].setdefault(
                int(r["year"]), {})[r["geography_code"]] = float(r["value"])

    cw = json.loads((ROOT / "data/admin_crosswalk.json")
                    .read_text(encoding="utf-8"))
    breaks = {k: set(v) for k, v in cw["breaks_by_soato"].items()}

    records, summary, convergence = [], {}, {}
    for iid, unit, nominal, label_uz in BASE:
        years = sorted(y for y, d in values[iid].items() if len(d) >= 50)
        nat_series = []
        for year in years:
            d = values[iid][year]
            items = [(c, names.get(c, c), x, pop.get((c, year)))
                     for c, x in sorted(d.items())]
            m = metrics(items)
            # Theil decomposition (population-weighted)
            regions = {}
            for it in items:
                regions.setdefault(it[0][:4], []).append(it)
            W = sum(p for _, _, _, p in items if p)
            mu = sum(x * p for _, _, x, p in items if p) / W
            between = within = 0.0
            reg_rows = {}
            for rc, ritems in sorted(regions.items()):
                rm = metrics(ritems)
                reg_rows[rc] = rm
                records.append({
                    "indicator_id": iid, "geography": "region",
                    "geography_code": rc, "year": year, "unit": unit,
                    "nominal": int(nominal), **rm,
                    "theil_between": "", "theil_within": "",
                    "theil_between_share_pct": ""})
                Wr = sum(p for _, _, _, p in ritems if p)
                mur = (sum(x * p for _, _, x, p in ritems if p) / Wr
                       if Wr else None)
                if Wr and mur and mu:
                    between += (Wr / W) * (mur / mu) * math.log(mur / mu)
                    within += (Wr / W) * (mur / mu) * (
                        theil([(x, p) for _, _, x, p in ritems if p])
                        or 0.0)
            total_t = m["theil_weighted"]
            share = (100 * between / total_t
                     if total_t and total_t > 0 else None)
            records.append({
                "indicator_id": iid, "geography": "national",
                "geography_code": "1700", "year": year, "unit": unit,
                "nominal": int(nominal), **m,
                "theil_between": round(between, 6),
                "theil_within": round(within, 6),
                "theil_between_share_pct": (
                    round(share, 3) if share is not None else "")})
            nat_series.append({
                "year": year, "n": m["n_districts"],
                "gini_weighted": m["gini_weighted"],
                "cv_weighted": m["cv_weighted"],
                "gini_unweighted": m["gini_unweighted"],
                "p90_p10": m["p90_p10"],
                "theil_between_share_pct": (
                    round(share, 3) if share is not None else None),
                "max_district": m["max_district"],
                "min_district": m["min_district"]})
            if year == years[-1]:
                summary[iid] = {
                    "label_uz": label_uz, "unit": unit,
                    "nominal": nominal, "latest_year": year,
                    "national": {k: m[k] for k in (
                        "n_districts", "gini_weighted", "cv_weighted",
                        "gini_unweighted", "p90_p10", "max_min",
                        "top_decile_share_pct", "theil_weighted")},
                    "theil_between_share_pct": (
                        round(share, 3) if share is not None else None),
                    "regions": {rc: {
                        "n": rm["n_districts"],
                        "gini_weighted": rm["gini_weighted"],
                        "cv_weighted": rm["cv_weighted"],
                        "p90_p10": rm["p90_p10"]}
                        for rc, rm in reg_rows.items()},
                    "series": nat_series}
        # sigma + beta convergence
        ys = [s["year"] for s in nat_series]
        sigma_g = ols([float(y) for y in ys],
                      [s["gini_weighted"] for s in nat_series])
        sigma_c = ols([float(y) for y in ys],
                      [s["cv_weighted"] for s in nat_series])
        start, end = years[0], years[-1]
        T = end - start
        beta = beta_all = None
        if T >= 3:
            def run(exclude_breaks):
                xs, gs, excl = [], [], 0
                for c, x0 in values[iid][start].items():
                    x1 = values[iid][end].get(c)
                    if not x1 or x0 <= 0 or x1 <= 0:
                        continue
                    if exclude_breaks and any(
                            start < b <= end for b in breaks.get(c, ())):
                        excl += 1
                        continue
                    xs.append(math.log(x0))
                    gs.append(math.log(x1 / x0) / T)
                out = ols(xs, gs)
                if out:
                    out["excluded_break_districts"] = excl
                    s = out["slope"]
                    out["implied_speed_pct"] = (
                        round(-100 * math.log(1 + s * T) / T, 3)
                        if -1 < s * T < 0 else None)
                return out
            beta, beta_all = run(True), run(False)
        convergence[iid] = {
            "start_year": start, "end_year": end, "nominal": nominal,
            "gini_weighted_first": nat_series[0]["gini_weighted"],
            "gini_weighted_latest": nat_series[-1]["gini_weighted"],
            "sigma_gini_slope_per_year": sigma_g["slope"] if sigma_g
            else None,
            "sigma_cv_slope_per_year": sigma_c["slope"] if sigma_c
            else None,
            "beta_excluding_breaks": beta,
            "beta_including_breaks": beta_all}

    ctx = {"phase": "10.1",
           "note": "Inter-district inequality is not household "
                   "inequality; see docs/INEQUALITY.md",
           "indicators": summary, "convergence": convergence}
    fields = list(records[0])
    with open(ROOT / "data/inequality.csv", "w", encoding="utf-8",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(records)
    (ROOT / "data/inequality.json").write_text(
        json.dumps(ctx, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    # --- docs/INEQUALITY.md ---
    ranked = sorted(summary.items(),
                    key=lambda kv: -(kv[1]["national"]["gini_weighted"]
                                     or 0))
    latest_rows = "\n".join(
        f"| {iid} | {s['latest_year']} | {s['national']['n_districts']} "
        f"| {s['national']['gini_weighted']} | "
        f"{s['national']['cv_weighted']} | {s['national']['p90_p10']} | "
        f"{s['national']['top_decile_share_pct']} | "
        f"{s['theil_between_share_pct']} |"
        for iid, s in ranked)
    conv_rows = "\n".join(
        f"| {iid} | {c['start_year']}–{c['end_year']} | "
        f"{c['gini_weighted_first']} → {c['gini_weighted_latest']} | "
        f"{c['sigma_gini_slope_per_year']} | "
        f"{c['beta_excluding_breaks']['slope'] if c['beta_excluding_breaks'] else '—'} "
        f"({c['beta_excluding_breaks']['t'] if c['beta_excluding_breaks'] else '—'}) | "
        f"{c['beta_excluding_breaks']['n'] if c['beta_excluding_breaks'] else '—'} | "
        f"{c['beta_including_breaks']['slope'] if c['beta_including_breaks'] else '—'} |"
        for iid, c in convergence.items())
    doc = f"""# Regional inequality analysis (Phase 10.1)

Implemented locally 2026-12-23, stacked on Phase 10.0, not merged/live.

**District inequality is not household inequality.** Everything here
measures disparities *between districts* (their averages or totals).
It says nothing about inequality between households or people within
a district, and must not be cited as if it did. The UI states this in
all five languages next to the table.

## Indicators and data

Computed only from already-published district data: the SIAT panel
plus Phase 7.1 district sewage/gas shares
(`data/environment_official.csv`). `industry_pc` is derived here as
industrial production (billion UZS, current prices) × 10⁶ / panel
population = thousand UZS per capita, current prices. Indicators:
{", ".join(i for i, *_ in BASE)}. Nominal series (wage, retail and
services per capita, industry and investment per capita) enter only
as within-year ratios, which are scale-free; no deflator is applied
and none is needed for a single year's Gini/CV/p90-p10. Years with
fewer than 50 districts are not computed (none occur for these
series in their published ranges).

## Formulas

For district values xᵢ with population weights wᵢ (same-year panel
population), W = Σwᵢ, μ = Σwᵢxᵢ/W:

- **Gini (weighted):** districts sorted by x; with cumulative weight
  Cᵢ, G = Σ wᵢxᵢ(2Cᵢ − wᵢ)/(W·Σwᵢxᵢ) − 1. Unweighted sets wᵢ = 1.
- **CV:** √(Σwᵢ(xᵢ−μ)²/W)/μ (population, not sample, variance).
- **p90/p10, max/min:** unweighted district quantiles (linear
  interpolation) and extremes, with the extreme districts named in
  the data file. Ratios are null (never infinite) when the
  denominator is zero — e.g. sewage/gas shares of 0% in some
  districts.
- **Top-decile share:** share of the unweighted district total held
  by the top ⌈n/10⌉ districts (concentration).
- **Theil T (weighted):** Σ (wᵢ/W)(xᵢ/μ)ln(xᵢ/μ), zero terms by
  continuity. Decomposition by region r: between =
  Σ (Wᵣ/W)(μᵣ/μ)ln(μᵣ/μ); within = Σ (Wᵣ/W)(μᵣ/μ)Tᵣ;
  between + within = T (checker-verified). The between share is the
  fraction of district inequality that is *between regions* rather
  than between districts of the same region.

## Latest-year national picture (ranked by weighted Gini)

| Indicator | Year | Districts | Gini (w) | CV (w) | p90/p10 | Top-decile share % | Between-region Theil % |
|---|---|---|---|---|---|---|---|
{latest_rows}

## Convergence

Sigma-convergence: OLS slope of the weighted Gini (and CV, in the
data file) on year. Beta-convergence: OLS of annualised log growth
between the first and latest year on log initial level; headline
estimate excludes districts with an administrative break in the
window (`data/admin_crosswalk.json`), sensitivity includes them.
A negative beta slope means initially-low districts grew faster —
necessary, not sufficient, for falling dispersion (regression to
the mean and measurement error also produce it). For nominal series
a common price change shifts the intercept only; regional price
differences are not controlled, so nominal beta slopes are
descriptive, not real convergence speeds. Implied speed
−ln(1+βT)/T is in the data file where defined.

| Indicator | Window | Gini (w) first → latest | Sigma slope/yr | Beta slope (t), excl. breaks | n | Beta incl. breaks |
|---|---|---|---|---|---|---|
{conv_rows}

## Limitations

- Between-district only; within-district (household) inequality is
  invisible here and typically larger.
- District boundaries change (Phase 8.1 crosswalk); long-window
  comparisons for break districts are flagged/excluded, not spliced.
- Shares bounded at 0–100% (water/sewage/gas, unemployment) have
  mechanically compressed Gini as coverage saturates; read p90/p10
  and the level alongside.
- Wage covers formal-sector average monthly wage as published;
  retail/services per capita reflect where turnover is recorded,
  not only where consumers live (Tashkent-city effect).
- Population "inequality" is concentration of people across
  administrative units, not welfare.

## Files

- `scripts/build_inequality.py` — reproducible build (this doc's
  tables are generated by it).
- `data/inequality.csv` — every indicator × year × geography
  (national + 14 regions) with all metrics and named extremes.
- `data/inequality.json` — latest-year summary, national series and
  convergence results; embedded in `index.html` (Region sector
  table: selected district's region vs country, wage-Gini trend
  chart), checker-verified. For the files to deploy as files, Sobir
  adds `data/inequality.csv data/inequality.json` to the Pages
  workflow copy line; the embedded copy works meanwhile.
"""
    (ROOT / "docs/INEQUALITY.md").write_text(doc, encoding="utf-8")

    # --- index.html: embed + Region-sector table/chart (idempotent) ---
    index_path = ROOT / "index.html"
    html = index_path.read_text(encoding="utf-8")
    block = "/*INEQ_START*/const INEQ=" + json.dumps(
        ctx, ensure_ascii=False, separators=(",", ":")) + ";/*INEQ_END*/"
    if "/*INEQ_START*/" in html:
        html = re.sub(r"/\*INEQ_START\*/.*?/\*INEQ_END\*/",
                      lambda _: block, html, flags=re.S)
    else:
        html = html.replace("const HIST=", block + "\nconst HIST=", 1)

    draw = (
        'function drawInequality(){if(typeof INEQ==="undefined")return;'
        'let tb=$("ineqstats");if(!tb)return;tb.replaceChildren();'
        'let rc=$("district").value.slice(0,4);'
        'let f3=v=>v==null?"—":(window.OT?window.OT.format(v,'
        '{minimumFractionDigits:3,maximumFractionDigits:3}):v);'
        'let f1=v=>v==null?"—":(window.OT?window.OT.format(v,'
        '{minimumFractionDigits:1,maximumFractionDigits:1}):v);'
        'for(let [iid,s] of Object.entries(INEQ.indicators)){'
        'let r=s.regions[rc],tr=document.createElement("tr");'
        'for(let t of [s.label_uz,s.latest_year,f3(r?.gini_weighted),'
        'f3(s.national.gini_weighted),'
        's.theil_between_share_pct==null?"—":'
        'f1(s.theil_between_share_pct)])'
        '{let td=document.createElement("td");td.textContent=t;'
        'tr.append(td)}tb.append(tr)}'
        'let svg=$("ineqchart");if(!svg)return;svg.replaceChildren();'
        'let ser=INEQ.indicators.wage.series.filter(s=>'
        's.gini_weighted!=null);if(ser.length<2)return;'
        'let ys=ser.map(s=>s.gini_weighted),mn=Math.min(...ys),'
        'mx=Math.max(...ys),pad=(mx-mn)*0.15||0.01;mn-=pad;mx+=pad;'
        'let X=y=>30+540*(y-ser[0].year)/Math.max(1,ser.at(-1).year-'
        'ser[0].year),Y=v=>120-100*(v-mn)/(mx-mn);'
        'let pl=document.createElementNS("http://www.w3.org/2000/svg",'
        '"polyline");pl.setAttribute("points",ser.map(s=>X(s.year)+","+'
        'Y(s.gini_weighted)).join(" "));pl.setAttribute("fill","none");'
        'pl.setAttribute("stroke","#7a3b86");'
        'pl.setAttribute("stroke-width","2.5");svg.append(pl);'
        'for(let [s,anch] of [[ser[0],"start"],[ser.at(-1),"end"]])'
        '{let tx=document.createElementNS('
        '"http://www.w3.org/2000/svg","text");'
        'tx.setAttribute("x",X(s.year));tx.setAttribute("y",138);'
        'tx.setAttribute("text-anchor",anch);'
        'tx.setAttribute("font-size","12");'
        'tx.textContent=s.year+" · "+f3(s.gini_weighted);'
        'svg.append(tx)}}\n')
    if "function drawInequality" in html:
        html = re.sub(r"function drawInequality\(\).*?\n(?=function \w)",
                      lambda _: draw, html, flags=re.S)
    else:
        html = html.replace("function render(){", draw + "function render(){",
                            1)
    if "drawInequality();" not in html:
        html = html.replace("drawProjections();",
                            "drawProjections();drawInequality();", 1)

    table = (
        '<h3 style="text-align:center" data-i18n="Tumanlararo '
        'tengsizlik: hudud va mamlakat">Tumanlararo tengsizlik: hudud '
        'va mamlakat</h3><table style="table-layout:fixed;width:100%;'
        'font-size:14px"><colgroup><col style="width:36%">'
        '<col style="width:12%"><col style="width:16%">'
        '<col style="width:16%"><col style="width:20%"></colgroup>'
        '<thead><tr><th>Ko‘rsatkich</th>'
        '<th>Yil</th><th data-i18n="Hudud Jini">Hudud Jini</th>'
        '<th data-i18n="Mamlakat Jini">Mamlakat Jini</th>'
        '<th data-i18n="Hududlararo Teyl ulushi (%)">Hududlararo '
        'Teyl ulushi (%)</th></tr></thead>'
        '<tbody id="ineqstats"></tbody></table>'
        f'<p id="ineqnote" style="text-align:center" '
        f'data-i18n="{NOTE_UZ}">{NOTE_UZ}</p>'
        '<h4 style="text-align:center" data-i18n="Ish haqi bo‘yicha '
        'tumanlararo Jini (aholi bilan vaznlangan)">Ish haqi '
        'bo‘yicha tumanlararo Jini (aholi bilan vaznlangan)</h4>'
        '<svg id="ineqchart" viewBox="0 0 600 145" role="img" '
        'aria-label="Inter-district wage Gini trend" '
        'style="width:100%;height:auto"></svg>')
    if 'id="ineqstats"' in html:
        html = re.sub(
            r'<h3 style="text-align:center" data-i18n="Tumanlararo '
            r'tengsizlik: hudud va mamlakat">.*?</svg>',
            lambda _: table, html, flags=re.S)
    else:
        anchor = '<p id="obregnote"'
        i = html.index(anchor)
        j = html.index("</p>", i) + len("</p>")
        html = html[:j] + table + html[j:]
    index_path.write_text(html, encoding="utf-8")

    # --- language.js rows (idempotent) ---
    lang_path = ROOT / "language.js"
    lang = lang_path.read_text(encoding="utf-8")
    new_rows = []
    all_strings = UI_STRINGS + [
        [labels["uz-Latn"], labels["uz-Latn"], labels["uz-Cyrl"],
         labels["en"], labels["ru"], labels["kaa"]]
        for labels in REGISTRY.values()]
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
    nat_rows = [r for r in records if r["geography"] == "national"]
    years_all = sorted({r["year"] for r in nat_rows})
    for iid, labels in REGISTRY.items():
        entry = {
            "indicator_id": iid, "theme": "inequality",
            "tier": "extended", "spatial_support": "national_context",
            "unit": ("%" if iid.endswith("between_share")
                     else "dimensionless"),
            "polarity": "neutral", "quality_flag": "derived",
            "source": "Ochiq Tuman Phase 10.1 derivation from published "
                      "district data (SIAT panel + Phase 7.1 district "
                      "amenity shares); formulas and limitations in "
                      "docs/INEQUALITY.md. Inter-district inequality "
                      "is not household inequality",
            "source_urls": ["https://siat.stat.uz/"],
            "calculation": "per indicator-year, nationally and within "
                           "each region: population-weighted and "
                           "unweighted Gini/CV, p90/p10, max/min with "
                           "named districts, top-decile share, "
                           "population-weighted Theil decomposed "
                           "between/within regions; sigma (Gini/CV "
                           "trend) and beta convergence (OLS log "
                           "growth on log initial level, break "
                           "districts excluded + sensitivity); "
                           "nominal series only as within-year ratios",
            "licence": "Derived from official aggregate statistics, "
                       "reusable with attribution (see "
                       "docs/DATA_POLICY.md)",
            "coverage": {"districts_with_data": 0,
                         "districts_total": 206,
                         "observations": len(records),
                         "years": [years_all[0], years_all[-1]]},
            "update_frequency": "annual, with panel update",
            "update_path": "scripts/build_inequality.py (Phase 10.1)",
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
    print("inequality records", len(records),
          "national", len(nat_rows), "indicators", len(BASE))
    for iid, s in ranked:
        c = convergence[iid]
        print(iid, s["latest_year"], "GiniW", s["national"]["gini_weighted"],
              "between%", s["theil_between_share_pct"],
              "sigma", c["sigma_gini_slope_per_year"],
              "beta", c["beta_excluding_breaks"]["slope"]
              if c["beta_excluding_breaks"] else None)


if __name__ == "__main__":
    main()
