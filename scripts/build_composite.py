"""Phase 10.3: transparent composite development index.

Four domains, equal domain weights by default (PROVISIONAL pending
Sobir's decision): Economy & work, Health, Housing & utilities,
Environment. 18 components, all published district data only, latest
common years stated per component (2025 panel/official; PM2.5 2024;
vegetation summer 2025 / change 2019-20 vs 2024-26).

Normalisation: mid-rank percentile 0-100 within each component
(polarity-adjusted, so 100 = best observed position), robust to the
extreme right tails in retail/services/doctors. Domain score = mean
of available component percentiles, requiring at least half the
domain's components. Composite = weighted mean of domain scores,
requiring >=3 of 4 domains AND >=75% of all 18 components; weights
renormalised over present domains. Missing is never imputed: the
Namangan city+district combined PM2.5/satellite group is not split
or duplicated, so those two districts have no Environment domain
and are scored on three domains, flagged in the data.

Sensitivity: equal-indicator weights, economy-heavy (40/20/20/20),
environment-heavy (20/20/20/40) and leave-one-domain-out; Spearman
rank correlation vs baseline and per-district rank range published.
The index is relative position among districts, not welfare, and
never replaces the underlying indicators (shown on the profile).

Run from repository root: python3 scripts/build_composite.py
"""
import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def L(a, b, c, d, e):
    return {"uz-Latn": a, "uz-Cyrl": b, "kaa": c, "ru": d, "en": e}


# domain -> [(component_id, source, year_label, polarity, justification)]
DOMAINS = {
    "economy_work": [
        ("wage", "panel", "2025", 1,
         "formal earnings level (nominal, within-year position only)"),
        ("unemployment", "panel", "2025", -1,
         "labour-market slack"),
        ("retail_pc", "panel", "2025", 1,
         "consumer-market activity per capita (nominal)"),
        ("services_pc", "panel", "2025", 1,
         "market-services activity per capita (nominal)"),
        ("enterprises_rate", "panel", "2025", 1,
         "business density per 1,000 residents"),
    ],
    "health": [
        ("doctors_rate", "panel", "2025", 1,
         "medical staffing per 10,000 (supply, concentrated in cities)"),
        ("beds_rate", "panel", "2025", 1,
         "hospital capacity per 10,000 (supply)"),
        ("vaccination_measles", "panel", "2025", 1,
         "preventive coverage, children under 1"),
        ("incidence_viral_hepatitis", "panel", "2025", -1,
         "disease burden per 100,000"),
        ("incidence_acute_intestinal", "panel", "2025", -1,
         "water/food-borne disease burden per 100,000"),
    ],
    "housing_utilities": [
        ("water_share", "panel", "2025", 1,
         "dwellings with water supply"),
        ("sewage_share", "env_official", "2025", 1,
         "dwellings with sewerage"),
        ("gas_share", "env_official", "2025", 1,
         "dwellings with natural gas"),
        ("hot_water_share", "env_official", "2025", 1,
         "dwellings with hot water"),
        ("heating_share", "env_official", "2025", 1,
         "dwellings with heating"),
    ],
    "environment": [
        ("pm25_exposure_population_weighted", "pm25", "2024", -1,
         "population-weighted PM2.5 exposure (modelled, ACAG)"),
        ("vegetation_fraction_sentinel", "satellite", "summer 2025", 1,
         "vegetation cover share (Sentinel-2, modelled)"),
        ("vegetation_change", "satellite", "2019-20 vs 2024-26", 1,
         "vegetation cover change (modelled)"),
    ],
}
DOMAIN_LABELS = {
    "economy_work": L("Iqtisodiyot va mehnat", "Иқтисодиёт ва меҳнат",
                      "Ekonomika hám miynet", "Экономика и труд",
                      "Economy & work"),
    "health": L("Sog‘liq", "Соғлиқ", "Densawlıq", "Здоровье", "Health"),
    "housing_utilities": L("Uy-joy va kommunal xizmatlar",
                           "Уй-жой ва коммунал хизматлар",
                           "Úy-jay hám kommunal xızmetler",
                           "Жильё и коммунальные услуги",
                           "Housing & utilities"),
    "environment": L("Atrof-muhit", "Атроф-муҳит", "Qorshaǵan ortalıq",
                     "Окружающая среда", "Environment"),
}
BASE_WEIGHTS = {d: 0.25 for d in DOMAINS}
SCENARIOS = {
    "equal_indicator": {d: len(c) / 18 for d, c in DOMAINS.items()},
    "economy_heavy": {"economy_work": .4, "health": .2,
                      "housing_utilities": .2, "environment": .2},
    "environment_heavy": {"economy_work": .2, "health": .2,
                          "housing_utilities": .2, "environment": .4},
}
for _d in DOMAINS:
    SCENARIOS[f"without_{_d}"] = {
        x: (0.0 if x == _d else 1 / 3) for x in DOMAINS}


def percentile_scores(values, polarity):
    """Mid-rank percentile 0-100; 100 = best (polarity-adjusted)."""
    vals = sorted(values.values())
    n = len(vals)
    out = {}
    for code, v in values.items():
        below = sum(1 for x in vals if x < v)
        ties = sum(1 for x in vals if x == v)
        pct = 100 * (below + 0.5 * (ties - 1)) / max(1, n - 1) if n > 1 else 100.0
        out[code] = pct if polarity > 0 else 100 - pct
    return out


def ranks(scores):
    """Competition rank, 1 = highest score; None stays None."""
    obs = [s for s in scores.values() if s is not None]
    return {c: (None if s is None else 1 + sum(1 for x in obs if x > s))
            for c, s in scores.items()}


def spearman(a, b):
    pairs = [(a[c], b[c]) for c in a if a[c] is not None and b[c] is not None]
    n = len(pairs)
    if n < 3:
        return None
    def rk(vals):
        order = sorted(range(n), key=lambda i: vals[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    ra, rb = rk([p[0] for p in pairs]), rk([p[1] for p in pairs])
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) *
                    sum((y - mb) ** 2 for y in rb))
    return num / den if den else None


def main():
    panel = list(csv.DictReader(open(ROOT / "data/SIAT_panel.csv",
                                     encoding="utf-8")))
    names = {}
    for r in panel:
        names[r["soato_code"]] = r["district_name_uz_lat"]
    codes = sorted(names)
    assert len(codes) == 206

    def panel_vals(k, y=2025):
        return {r["soato_code"]: float(r[k]) for r in panel
                if int(r["year"]) == y and r[k] != ""}

    env = list(csv.DictReader(open(ROOT / "data/environment_official.csv",
                                   encoding="utf-8")))
    sat = list(csv.DictReader(open(ROOT / "data/environment_satellite.csv",
                                   encoding="utf-8")))
    pm = list(csv.DictReader(
        open(ROOT / "data/pm25_district_2015_2024.csv", encoding="utf-8")))

    def raw(source, k):
        if source == "panel":
            return panel_vals(k)
        if source == "env_official":
            return {r["geography_code"]: float(r["value"]) for r in env
                    if r["indicator_id"] == k and int(r["year"]) == 2025}
        if source == "satellite":
            # combined Namangan group never split/duplicated
            return {r["district_code"]: float(r["value"]) for r in sat
                    if r["indicator_id"] == k and "+" not in r["district_code"]
                    and r["value"] != ""}
        if source == "pm25":
            return {r["district_code"]:
                    float(r["pm25_population_weighted_ugm3"])
                    for r in pm if int(r["year"]) == 2024
                    and "+" not in r["district_code"]}
        raise ValueError(source)

    comp_meta, comp_raw, comp_score = {}, {}, {}
    for domain, comps in DOMAINS.items():
        for cid, source, year, pol, why in comps:
            vals = raw(source, cid)
            assert set(vals) <= set(codes), cid
            comp_raw[cid] = vals
            comp_score[cid] = percentile_scores(vals, pol)
            comp_meta[cid] = {"domain": domain, "source": source,
                              "year": year, "polarity": pol,
                              "justification": why, "n_districts": len(vals)}

    domain_score, domain_n = {}, {}
    for domain, comps in DOMAINS.items():
        need = math.ceil(len(comps) / 2)
        domain_score[domain], domain_n[domain] = {}, {}
        for c in codes:
            got = [comp_score[cid][c] for cid, *_ in comps
                   if c in comp_score[cid]]
            domain_n[domain][c] = len(got)
            domain_score[domain][c] = (sum(got) / len(got)
                                       if len(got) >= need else None)

    def composite(weights):
        out = {}
        for c in codes:
            present = [d for d in DOMAINS
                       if domain_score[d][c] is not None and weights[d] > 0]
            n_comp = sum(domain_n[d][c] for d in DOMAINS)
            if len(present) < 3 or n_comp < 14:  # >=3 domains, >=75% of 18
                out[c] = None
                continue
            w = sum(weights[d] for d in present)
            out[c] = sum(weights[d] * domain_score[d][c]
                         for d in present) / w
        return out

    base = composite(BASE_WEIGHTS)
    base_rank = ranks(base)
    scen_scores = {s: composite(w) for s, w in SCENARIOS.items()}
    scen_ranks = {s: ranks(v) for s, v in scen_scores.items()}
    sensitivity = {s: {"weights": SCENARIOS[s],
                       "spearman_vs_baseline": round(spearman(base, v), 4),
                       "n_scored": sum(1 for x in v.values() if x is not None)}
                   for s, v in scen_scores.items()}

    rows = []
    for c in codes:
        all_ranks = [base_rank[c]] + [scen_ranks[s][c] for s in SCENARIOS
                                      if scen_ranks[s][c] is not None]
        row = {"soato_code": c, "district_name_uz_lat": names[c],
               "composite_score": base[c], "composite_rank": base_rank[c],
               "n_scored": sum(1 for x in base.values() if x is not None),
               "components_present": sum(domain_n[d][c] for d in DOMAINS),
               "components_total": 18,
               "domains_present": sum(1 for d in DOMAINS
                                      if domain_score[d][c] is not None),
               "rank_min_sensitivity": min(all_ranks) if all_ranks else None,
               "rank_max_sensitivity": max(all_ranks) if all_ranks else None}
        for d in DOMAINS:
            row[f"domain_{d}"] = domain_score[d][c]
        for s in SCENARIOS:
            row[f"rank_{s}"] = scen_ranks[s][c]
        for cid in comp_meta:
            row[f"pct_{cid}"] = comp_score[cid].get(c)
            row[f"val_{cid}"] = comp_raw[cid].get(c)
        rows.append(row)

    fields = list(rows[0])
    with open(ROOT / "data/composite.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r[k] is None else
                            round(r[k], 4) if isinstance(r[k], float)
                            else r[k]) for k in fields})

    scored = [r for r in rows if r["composite_score"] is not None]
    by_rank = sorted(scored, key=lambda r: r["composite_rank"])
    summary = {
        "phase": "10.3",
        "note": "Relative position among districts (percentile-based), "
                "not welfare; never replaces the underlying indicators. "
                "Equal domain weights are provisional pending Sobir's "
                "decision. Missing components are never imputed.",
        "weights_provisional": True,
        "base_weights": BASE_WEIGHTS,
        "domains": {d: {"labels": DOMAIN_LABELS[d],
                        "components": [c[0] for c in comps]}
                    for d, comps in DOMAINS.items()},
        "components": comp_meta,
        "normalisation": "mid-rank percentile 0-100 per component, "
                         "polarity-adjusted (100 = best observed)",
        "missing_rule": "domain needs >=half its components; composite "
                        "needs >=3 of 4 domains and >=14 of 18 "
                        "components (>=75%); weights renormalised over "
                        "present domains; no imputation",
        "sensitivity": sensitivity,
        "n_scored": len(scored),
        "districts": {r["soato_code"]: {
            "score": None if r["composite_score"] is None
                     else round(r["composite_score"], 2),
            "rank": r["composite_rank"], "n": r["n_scored"],
            "domains": {d: None if r[f"domain_{d}"] is None
                        else round(r[f"domain_{d}"], 2) for d in DOMAINS},
            "rank_range": [r["rank_min_sensitivity"],
                           r["rank_max_sensitivity"]],
            "components_present": r["components_present"],
            "component_pct": {cid: None if r[f"pct_{cid}"] is None
                              else round(r[f"pct_{cid}"], 1)
                              for cid in comp_meta},
        } for r in rows},
        "top10": [{"soato_code": r["soato_code"],
                   "name": r["district_name_uz_lat"],
                   "score": round(r["composite_score"], 2),
                   "rank": r["composite_rank"]} for r in by_rank[:10]],
        "bottom10": [{"soato_code": r["soato_code"],
                      "name": r["district_name_uz_lat"],
                      "score": round(r["composite_score"], 2),
                      "rank": r["composite_rank"]} for r in by_rank[-10:]],
    }
    (ROOT / "data/composite.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    # embedded copy for the profile (checker-verified equal to file)
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    block = ("/*COMP_START*/const COMP="
             + json.dumps(summary, ensure_ascii=False,
                          separators=(",", ":"))
             + "/*COMP_END*/")
    if "/*COMP_START*/" in html:
        html = re.sub(r"/\*COMP_START\*/.*?/\*COMP_END\*/",
                      lambda _: block, html, flags=re.S)
    else:
        assert "/*BENCH_END*/" in html
        html = html.replace("/*BENCH_END*/", "/*BENCH_END*/\n" + block, 1)
    (ROOT / "index.html").write_text(html, encoding="utf-8")

    # registry entries, idempotent
    registry = json.loads((ROOT / "data/indicator_registry.json")
                          .read_text(encoding="utf-8"))
    new = [
        ("composite_development_score", "score 0-100 (percentile-based)",
         L("Kompozit rivojlanish balli (0–100, nisbiy)",
           "Композит ривожланиш балли (0–100, нисбий)",
           "Kompozit rawajlanıw ballı (0–100, salıstırmalı)",
           "Композитный балл развития (0–100, относительный)",
           "Composite development score (0–100, relative)")),
        ("composite_development_rank", "rank (1 = highest score)",
         L("Kompozit reyting (1 = eng yuqori ball)",
           "Композит рейтинг (1 = энг юқори балл)",
           "Kompozit reyting (1 = eń joqarı ball)",
           "Композитный рейтинг (1 = самый высокий балл)",
           "Composite rank (1 = highest score)")),
    ] + [(f"composite_domain_{d}", "domain score 0-100 (percentile-based)",
          L(f"{DOMAIN_LABELS[d]['uz-Latn']} (kompozit soha balli)",
            f"{DOMAIN_LABELS[d]['uz-Cyrl']} (композит соҳа балли)",
            f"{DOMAIN_LABELS[d]['kaa']} (kompozit taraw ballı)",
            f"{DOMAIN_LABELS[d]['ru']} (композитный балл домена)",
            f"{DOMAIN_LABELS[d]['en']} (composite domain score)"))
         for d in DOMAINS] + [
        ("composite_rank_range_sensitivity", "rank range across scenarios",
         L("Reyting oralig‘i (vazn ssenariylari)",
           "Рейтинг оралиғи (вазн сценарийлари)",
           "Reyting aralıǵı (salmaq scenariyleri)",
           "Диапазон рейтинга (сценарии весов)",
           "Rank range (weight scenarios)"))]
    keep = [i for i in registry["indicators"]
            if not i["indicator_id"].startswith("composite_")]
    for iid, unit, labels in new:
        keep.append({
            "indicator_id": iid, "theme": "composite",
            "tier": "extended", "spatial_support": "district_measured",
            "unit": unit, "polarity": "higher_better",
            "quality_flag": "derived",
            "source": "Ochiq Tuman Phase 10.3 derivation from published "
                      "district data only (SIAT panel/official 2025, "
                      "PM2.5 2024, vegetation 2025); relative position, "
                      "not welfare; equal domain weights provisional "
                      "pending Sobir's decision; method in "
                      "docs/COMPOSITE.md",
            "source_urls": ["https://siat.stat.uz/"],
            "calculation": "18 components in 4 domains (economy & work, "
                           "health, housing & utilities, environment), "
                           "mid-rank percentile 0-100 polarity-adjusted, "
                           "domain mean (>=half components), equal domain "
                           "weights renormalised over present domains "
                           "(>=3 domains, >=14/18 components, no "
                           "imputation); sensitivity scenarios published",
            "licence": "Derived from official aggregate statistics and "
                       "CC BY modelled layers, reusable with attribution "
                       "(see docs/DATA_POLICY.md)",
            "coverage": {"districts_with_data": len(scored),
                         "districts_total": 206,
                         "observations": len(scored),
                         "years": [2024, 2025]},
            "update_frequency": "annual, with panel update",
            "update_path": "scripts/build_composite.py (Phase 10.3)",
            "labels": labels, "definition": None,
            "definition_status": "pending — formal five-language "
                                 "definitions in Phase 13.1; Karakalpak "
                                 "labels pending native review",
        })
    registry["indicators"] = keep
    # Phase 14.0 QA: never wipe Phase 13.1 definitions on regeneration.
    _old_path = ROOT / "data/indicator_registry.json"
    if _old_path.exists():
        _old = {i["indicator_id"]: i for i in
                json.loads(_old_path.read_text(encoding="utf-8"))["indicators"]}
        for _ind in registry["indicators"]:
            _prev = _old.get(_ind["indicator_id"])
            if _prev and _prev.get("definition") and not _ind.get("definition"):
                _ind["definition"] = _prev["definition"]
                _ind["definition_status"] = _prev["definition_status"]
    (ROOT / "data/indicator_registry.json").write_text(
        json.dumps(registry, ensure_ascii=False, indent=1), encoding="utf-8")

    # docs/COMPOSITE.md (generated tables; method text fixed here)
    def table(rs):
        out = ["| Rank | District | SOATO | Score | Economy | Health | "
               "Housing | Environment | Rank range |",
               "|---|---|---|---|---|---|---|---|---|"]
        for r in rs:
            def fmt(x):
                return "—" if x is None else f"{x:.1f}"
            out.append(
                f"| {r['composite_rank']} | {r['district_name_uz_lat']} | "
                f"{r['soato_code']} | {r['composite_score']:.2f} | "
                f"{fmt(r['domain_economy_work'])} | "
                f"{fmt(r['domain_health'])} | "
                f"{fmt(r['domain_housing_utilities'])} | "
                f"{fmt(r['domain_environment'])} | "
                f"{r['rank_min_sensitivity']}–{r['rank_max_sensitivity']} |")
        return "\n".join(out)

    comp_rows = "\n".join(
        f"| {DOMAINS and d} | {cid} | {meta['year']} | "
        f"{'higher better' if meta['polarity'] > 0 else 'lower better'} | "
        f"{meta['n_districts']} | {meta['justification']} |"
        for d, comps in DOMAINS.items()
        for cid, *_ in comps
        for meta in [comp_meta[cid]])
    sens_rows = "\n".join(
        f"| {s} | " + ", ".join(f"{d} {w:.3f}"
                                for d, w in v["weights"].items())
        + f" | {v['spearman_vs_baseline']:.4f} | {v['n_scored']} |"
        for s, v in sensitivity.items())
    widths = [r["rank_max_sensitivity"] - r["rank_min_sensitivity"]
              for r in scored]
    doc = f"""# Composite development index (Phase 10.3)

Implemented locally 2026-12-23, stacked on 10.2, **not merged/live**.
Reproducible: `python3 scripts/build_composite.py` →
`data/composite.csv` (206 districts, component values + percentiles,
domain scores, scenario ranks) and `data/composite.json` (embedded in
the profile as `COMP`, checker-verified).

**The index is relative position among districts, not welfare.** A
score of 70 means the district sits, on average across components, at
about the 70th percentile of districts — nothing about absolute
living standards, and districts can all improve while scores stay
flat. It never replaces the underlying indicators: every component
value is on the district profile (Overview grouped stats and the
environmental sectors), and the profile composite block lists each
component's percentile alongside the score.

**Weights are provisional.** Equal domain weights (25% each) are the
default pending Sobir's decision; the sensitivity table below shows
how much that choice matters.

## Components (18, published district data only)

Latest common years: panel/official amenities 2025, PM2.5 exposure
2024 (latest published), vegetation summer 2025 and change
2019–20 vs 2024–26. Nominal money components (wage, retail/services
per capita) enter only as within-year positions, so inflation does
not move scores. Excluded deliberately: population size/growth
(scale, not development), births/migration (no unambiguous polarity),
industry/investment/export per capita (single-plant volatility —
see Phase 10.1 Gini 0.620), commissioned facilities (lumpy annual
flows), housing-stock composition (2018, discontinued), pupils
(count, no district denominator), summer LST (28/205 groups missing
the coverage gate), built-up share and climatic water deficit
(ambiguous polarity / geographic destiny).

| Domain | Component | Year | Polarity | Districts | Justification |
|---|---|---|---|---|---|
{comp_rows}

## Method

1. **Normalisation:** mid-rank percentile 0–100 within each
   component, polarity-adjusted (100 = best observed position).
   Percentiles, not min–max: retail/services per capita and doctors
   per 10,000 have extreme right tails that would compress every
   other district under min–max; percentiles also need no
   winsorisation choice. Cost: distances are discarded — a district
   twice as good and 1% better can score alike. That is stated, not
   hidden.
2. **Domain score:** mean of available component percentiles,
   requiring at least half the domain's components.
3. **Composite:** weighted mean of domain scores, equal domain
   weights (0.25 each), requiring ≥3 of 4 domains **and** ≥14 of 18
   components (≥75%); weights renormalised over present domains.
   Missing components are never imputed.
4. **Namangan city + Namangan district:** PM2.5 and satellite layers
   exist only for the combined group, which is never split or
   duplicated, so both districts have no Environment domain and are
   scored on three domains (15/18 components), flagged by
   `domains_present=3` in the CSV and shown as missing in the UI.
5. **Rank:** competition ranking, 1 = highest score, among
   {len(scored)} scored districts.

## Sensitivity to weights

| Scenario | Domain weights | Spearman ρ vs baseline | Scored |
|---|---|---|---|
{sens_rows}

Per-district rank range across baseline + all scenarios is published
(`rank_min/max_sensitivity`); median width
{sorted(widths)[len(widths)//2]} ranks, widest {max(widths)} ranks.
Leave-one-domain-out is the harshest test: a district whose rank
collapses without one domain is carried by that domain, and the
domain bars on the profile show which.

## Top 10

{table(by_rank[:10])}

## Bottom 10

{table(by_rank[-10:])}

## Caveats

- Relative, not absolute; not a welfare or poverty measure (no
  district income/poverty series exists — Phase 8.3 regional only).
- Supply-side health components reward city hospital concentration;
  doctors/beds per 10,000 measure where facilities sit, not access
  or outcomes. Vaccination is near ceiling (95.3–100%) so its
  percentiles amplify tiny differences.
- Vegetation cover rewards irrigated/green geography; PM2.5 and
  vegetation are modelled (ACAG/Sentinel-2), the rest official.
- The two Namangan districts' rank ranges include a renormalisation
  artefact: raising the Environment weight cannot hurt a district
  with no Environment domain, because weights renormalise over its
  three present domains (and leave-one-out scenarios that would
  leave it with two domains are unscored, shown empty in the CSV).
- Equal weights are a choice, not a finding. Sobir may reweight;
  rerunning the script with new `BASE_WEIGHTS` republishes scores,
  ranks, sensitivity and this document.
- District boundaries/administrative history (Phase 8.1) do not
  affect a single-year cross-section, but scores must not be
  differenced across boundary changes in future annual editions
  without the crosswalk.
"""
    (ROOT / "docs/COMPOSITE.md").write_text(doc, encoding="utf-8")
    print(f"scored {len(scored)}/206; top {by_rank[0]['district_name_uz_lat']} "
          f"{by_rank[0]['composite_score']:.2f}; bottom "
          f"{by_rank[-1]['district_name_uz_lat']} "
          f"{by_rank[-1]['composite_score']:.2f}")
    for s, v in sensitivity.items():
        print(s, v["spearman_vs_baseline"], v["n_scored"])


if __name__ == "__main__":
    main()
