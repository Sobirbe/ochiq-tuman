"""Phase 10.2: district benchmarking against region, country and peers.

Derived only from the published SIAT panel. For every panel indicator
and district, at the district's latest observed year, computed against
districts observed in that same year (missing stays missing; ranks are
only among observed values):

- rank (1 = highest value; competition ranking, ties share the rank)
  and percentile (scaled mid-rank, formula in docs/BENCHMARKING.md);
- region and national averages: population-weighted for rates,
  shares and per-capita indicators; employment-weighted for the wage;
  simple district mean for counts/totals (labelled as such). The
  simple mean is also published alongside in the CSV;
- index to national average = 100 where the average is positive and
  the value is non-negative (not for net migration);
- peer-group median. Peer typology (transparent, population-based):
  city units (SOATO type digit 4), Tashkent city districts, and
  districts by latest population: large >= 200k, medium 100-200k,
  small < 100k. Groups are fixed from the latest population year and
  listed in full in data/benchmarking.json.

The profile UI recomputes the same figures client-side from the panel
(embedded BENCH carries only peer group, polarity and weight method);
scripts/check_site.py recomputes the CSV and embedded map.

Run from repository root: python3 scripts/build_benchmarking.py
"""
import csv
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def L(a, b, c, d, e):
    return {"uz-Latn": a, "uz-Cyrl": b, "kaa": c, "ru": d, "en": e}


# Weight method per panel indicator: "population" for rates/shares/
# per-capita, "employed" for wage, "none" (simple district mean) for
# counts and totals.
WEIGHT = {
    "population": "none", "births_rate": "population",
    "net_migration": "population", "age65_share": "population",
    "kids_3_5": "none", "kids_7_13": "none",
    "unemployment": "population", "employed": "none",
    "wage": "employed", "enterprises_rate": "population",
    "new_firms_rate": "population", "doctors_rate": "population",
    "beds_rate": "population", "outpatient": "none",
    "water_share": "population", "retail_pc": "population",
    "services_pc": "population", "industry_output": "none",
    "industry_volume_index": "none", "investment_fixed_assets": "none",
    "investment_fixed_assets_pc": "population",
    "construction_output": "none", "housing_commissioned_area": "none",
    "market_services_output": "none", "export_volume": "none",
    "export_pc": "population", "import_volume": "none",
    "small_businesses_operating": "none", "small_businesses_new": "none",
    "pupils_total": "none", "hospitals": "none",
    "doctors_count": "none", "hospital_beds": "none",
    "vaccination_tetanus": "population",
    "vaccination_measles": "population",
    "incidence_acute_intestinal": "population",
    "incidence_viral_hepatitis": "population",
    "incidence_measles": "population",
    "incidence_brucellosis": "population",
    "housing_stock_area": "none", "dwellings_total": "none",
    "dwellings_apartment_buildings": "none",
    "dwellings_individual_houses": "none", "dwellings_1_room": "none",
    "dwellings_2_rooms": "none", "dwellings_3_rooms": "none",
    "dwellings_4_rooms": "none", "dwellings_5_rooms": "none",
    "dwellings_6plus_rooms": "none", "commissioned_school_places": "none",
    "commissioned_hospital_beds": "none",
    "commissioned_polyclinic_visits": "none",
    "commissioned_water_networks": "none",
    "commissioned_gas_networks": "none",
}

PEER_LABELS = {
    "city": L("shaharlar", "шаҳарлар", "qalalar", "города", "cities"),
    "tashkent_districts": L(
        "Toshkent shahri tumanlari", "Тошкент шаҳри туманлари",
        "Tashkent qalası rayonları", "районы города Ташкента",
        "Tashkent city districts"),
    "district_large": L(
        "yirik tumanlar (≥200 ming)", "йирик туманлар (≥200 минг)",
        "úlken rayonlar (≥200 mıń)", "крупные районы (≥200 тыс.)",
        "large districts (≥200k)"),
    "district_medium": L(
        "o‘rta tumanlar (100–200 ming)", "ўрта туманлар (100–200 минг)",
        "orta rayonlar (100–200 mıń)", "средние районы (100–200 тыс.)",
        "medium districts (100–200k)"),
    "district_small": L(
        "kichik tumanlar (<100 ming)", "кичик туманлар (<100 минг)",
        "kishi rayonlar (<100 mıń)", "малые районы (<100 тыс.)",
        "small districts (<100k)"),
}


def peer_group(code, pop):
    if code[4] == "4":
        return "city"
    if code[:4] == "1726":
        return "tashkent_districts"
    if pop >= 200000:
        return "district_large"
    if pop >= 100000:
        return "district_medium"
    return "district_small"


def main():
    panel = list(csv.DictReader(open(ROOT / "data/SIAT_panel.csv",
                                     encoding="utf-8")))
    indicators = [k for k in panel[0] if k not in
                  ("district_id", "soato_code", "district_name_uz_lat",
                   "year")]
    assert set(indicators) == set(WEIGHT), (
        set(indicators) ^ set(WEIGHT))
    registry = json.loads((ROOT / "data/indicator_registry.json")
                          .read_text(encoding="utf-8"))
    polarity = {i["indicator_id"]: i["polarity"]
                for i in registry["indicators"]}
    assert all(k in polarity for k in indicators)

    by_code = {}
    for r in panel:
        by_code.setdefault(r["soato_code"], []).append(r)
    latest_pop = {}
    for code, rows in by_code.items():
        obs = [r for r in rows if r["population"]]
        r = max(obs, key=lambda r: int(r["year"]))
        latest_pop[code] = (int(r["year"]), float(r["population"]))
    pop_year = max(y for y, _ in latest_pop.values())
    peer = {c: peer_group(c, p) for c, (_, p) in latest_pop.items()}
    groups = {g: sorted(c for c in peer if peer[c] == g)
              for g in PEER_LABELS}

    # value[ indicator ][ year ][ code ], weights likewise
    vals = {k: {} for k in indicators}
    wts = {"population": {}, "employed": {}}
    for r in panel:
        y, c = int(r["year"]), r["soato_code"]
        for k in indicators:
            if r[k] != "":
                vals[k].setdefault(y, {})[c] = float(r[k])
        for w in wts:
            if r[w] != "":
                wts[w].setdefault(y, {})[c] = float(r[w])

    def average(k, y, codes):
        d = vals[k][y]
        obs = [c for c in codes if c in d]
        if not obs:
            return None, None, 0
        simple = sum(d[c] for c in obs) / len(obs)
        w = WEIGHT[k]
        if w == "none":
            return simple, simple, len(obs)
        pairs = [(d[c], wts[w][y][c]) for c in obs
                 if c in wts[w].get(y, {}) and wts[w][y][c] > 0]
        if not pairs:
            return simple, simple, len(obs)
        return (sum(x * wt for x, wt in pairs) / sum(wt for _, wt in pairs),
                simple, len(obs))

    rows_out = []
    for k in indicators:
        latest_year = {}
        for y, d in vals[k].items():
            for c in d:
                latest_year[c] = max(latest_year.get(c, 0), y)
        for code in sorted(latest_year):
            y = latest_year[code]
            d = vals[k][y]
            v = d[code]
            n = len(d)
            rank = 1 + sum(1 for x in d.values() if x > v)
            below = sum(1 for x in d.values() if x < v)
            ties = sum(1 for x in d.values() if x == v)
            pct = 100 * (below + 0.5 * (ties - 1)) / max(1, n - 1) \
                if n > 1 else 100.0
            region = code[:4]
            reg_codes = [c for c in by_code if c[:4] == region]
            reg_avg, reg_simple, _ = average(k, y, reg_codes)
            nat_avg, nat_simple, _ = average(k, y, list(by_code))
            index = (100 * v / nat_avg
                     if nat_avg and nat_avg > 0 and v >= 0 else None)
            g = peer[code]
            peer_vals = [d[c] for c in groups[g] if c in d]
            rows_out.append({
                "indicator_id": k, "soato_code": code, "year": y,
                "value": v, "rank": rank, "n_districts": n,
                "percentile": round(pct, 2),
                "region_average": reg_avg,
                "region_simple_mean": reg_simple,
                "national_average": nat_avg,
                "national_simple_mean": nat_simple,
                "index_national_100": index,
                "peer_group": g, "peer_n": len(peer_vals),
                "peer_median": statistics.median(peer_vals),
                "weight_method": WEIGHT[k], "polarity": polarity[k],
            })

    fields = list(rows_out[0])
    with open(ROOT / "data/benchmarking.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows_out:
            w.writerow({k: ("" if r[k] is None else
                            round(r[k], 6) if isinstance(r[k], float)
                            else r[k]) for k in fields})

    summary = {
        "phase": "10.2",
        "note": "Rank 1 = highest value, among districts observed in "
                "the same year; missing stays missing. Averages are "
                "population-weighted for rates/shares/per-capita, "
                "employment-weighted for wage, simple district means "
                "for counts/totals; simple means published alongside. "
                "See docs/BENCHMARKING.md.",
        "peer_base_population_year": pop_year,
        "peer_groups": {g: {"labels": PEER_LABELS[g], "n": len(cs),
                            "districts": cs}
                        for g, cs in groups.items()},
        "indicators": {k: {"weight_method": WEIGHT[k],
                           "polarity": polarity[k],
                           "latest_year": max(vals[k])}
                       for k in indicators},
        "records": len(rows_out),
    }
    (ROOT / "data/benchmarking.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1),
        encoding="utf-8")

    bench = {"phase": "10.2", "peer": peer,
             "weight": {k: WEIGHT[k] for k in indicators},
             "polarity": {k: polarity[k] for k in indicators}}
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    block = "/*BENCH_START*/let BENCH;/*BENCH_END*/"  # lazy-loaded JSON, not embedded (perf)
    if "/*BENCH_START*/" in html:
        html = re.sub(r"/\*BENCH_START\*/.*?/\*BENCH_END\*/",
                      lambda _: block, html, flags=re.S)
    else:
        assert "/*INEQ_END*/" in html
        html = html.replace("/*INEQ_END*/", "/*INEQ_END*/\n" + block, 1)
    (ROOT / "index.html").write_text(html, encoding="utf-8")

    # registry: five derived benchmarking indicators, idempotent
    years = [min(int(r["year"]) for r in panel),
             max(int(r["year"]) for r in panel)]
    new = [
        ("benchmark_rank", "rank (1 = highest)",
         L("Tuman reytingi (1 = eng yuqori)", "Туман рейтинги (1 = энг юқори)",
           "Rayon reytingi (1 = eń joqarı)", "Рейтинг района (1 = самый высокий)",
           "District rank (1 = highest)")),
        ("benchmark_percentile", "percentile 0-100",
         L("Tuman foizili", "Туман фоизили", "Rayon procentili",
           "Процентиль района", "District percentile")),
        ("benchmark_index_national", "index, national average = 100",
         L("Indeks (mamlakat o‘rtachasi = 100)",
           "Индекс (мамлакат ўртачаси = 100)",
           "Indeks (mámleket ortashası = 100)",
           "Индекс (среднее по стране = 100)",
           "Index (national average = 100)")),
        ("benchmark_region_average", "same unit as indicator",
         L("Hudud o‘rtachasi (taqqoslash)", "Ҳудуд ўртачаси (таққослаш)",
           "Aymaq ortashası (salıstırıw)", "Среднее по региону (бенчмарк)",
           "Region average (benchmark)")),
        ("benchmark_peer_median", "same unit as indicator",
         L("O‘xshash tumanlar medianasi", "Ўхшаш туманлар медианаси",
           "Uqsas rayonlar medianası", "Медиана похожих районов",
           "Peer-group median")),
    ]
    keep = [i for i in registry["indicators"]
            if not i["indicator_id"].startswith("benchmark_")]
    for iid, unit, labels in new:
        keep.append({
            "indicator_id": iid, "theme": "benchmarking",
            "tier": "extended", "spatial_support": "district_measured",
            "unit": unit, "polarity": "neutral",
            "quality_flag": "derived",
            "source": "Ochiq Tuman Phase 10.2 derivation from the "
                      "published SIAT panel; rank 1 = highest among "
                      "districts observed in the same year, missing "
                      "stays missing; method in docs/BENCHMARKING.md",
            "source_urls": ["https://siat.stat.uz/"],
            "calculation": "per indicator and district at its latest "
                           "observed year vs same-year districts: "
                           "competition rank, mid-rank percentile, "
                           "region/national averages (population-"
                           "weighted for rates/shares/per-capita, "
                           "employment-weighted wage, simple means "
                           "for counts/totals), index national=100, "
                           "peer-group median (city / Tashkent "
                           "districts / district size bands)",
            "licence": "Derived from official aggregate statistics, "
                       "reusable with attribution (see "
                       "docs/DATA_POLICY.md)",
            "coverage": {"districts_with_data": len(by_code),
                         "districts_total": len(by_code),
                         "observations": len(rows_out),
                         "years": years},
            "update_frequency": "annual, with panel update",
            "update_path": "scripts/build_benchmarking.py (Phase 10.2)",
            "labels": labels, "definition": None,
            "definition_status": "pending — formal five-language "
                                 "definitions in Phase 13.1; "
                                 "Karakalpak labels pending native "
                                 "review",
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
        json.dumps(registry, ensure_ascii=False, indent=1),
        encoding="utf-8")

    # docs
    names = {c: rows[0]["district_name_uz_lat"]
             for c, rows in by_code.items()}
    ex = [r for r in rows_out if r["soato_code"] == "1735401"
          and r["indicator_id"] in ("wage", "doctors_rate",
                                    "unemployment", "population")]
    lines = [
        "# District benchmarking (Phase 10.2)", "",
        "Every district indicator on the profile carries context: rank",
        "among districts observed in the same year (1 = highest),",
        "percentile, region average, national average, index to the",
        "national average (= 100) and the median of a peer group of",
        "similar districts. The headline population card shows its rank.",
        "Missing stays missing: a district with no value gets no rank,",
        "and ranks are computed only among observed values, so `n` can",
        "be below 206 for discontinued or newly formed series.", "",
        "## Averages", "",
        "- Rates, shares and per-capita indicators: **population-",
        "  weighted** region/national averages (same-year population).",
        "- Average wage: **employment-weighted** (same-year employed).",
        "- Counts and totals (population, hospitals, industry output…):",
        "  **simple district mean**, labelled as an average district,",
        "  not a per-capita figure.",
        "- The simple mean is published next to the weighted average in",
        "  `data/benchmarking.csv` for every indicator, so the choice is",
        "  auditable. Per-indicator method: `weight_method` column and",
        "  `data/benchmarking.json`.",
        "- Index = 100 × value / national average, only where the",
        "  average is positive and the value non-negative (never for",
        "  net migration). Nominal indicators are compared within one",
        "  year only; the index is scale-free.", "",
        "## Rank, percentile, polarity", "",
        "Rank 1 is always the **highest** value (competition ranking;",
        "ties share a rank). Percentile is the scaled mid-rank",
        "`100 × (below + 0.5 × (ties − 1)) / (n − 1)` among the `n`",
        "observed districts: the lowest observed value scores 0, the",
        "highest 100, ties split the middle. It is not the simple",
        "share of districts below. For `higher_worse` indicators",
        "(unemployment, disease incidence) the profile line adds",
        "\"higher = worse\" in all five languages so rank 1 is not read",
        "as best.", "",
        "## Peer groups", "",
        f"Fixed from {pop_year} population and SOATO unit type; full",
        "membership in `data/benchmarking.json`:", "",
        "| Group | Districts |", "|---|---|",
    ]
    for g, cs in groups.items():
        lines.append(f"| {PEER_LABELS[g]['en']} (`{g}`) | {len(cs)} |")
    lines += [
        "", "City units are SOATO type digit 4; Tashkent city districts",
        "are separated because they are urban districts of a capital,",
        "not comparable with rural districts of similar population.",
        "Peer figure shown is the **median** of observed peer values in",
        "the same year (robust to capital-city outliers).", "",
        "## Data", "",
        f"`data/benchmarking.csv`: {len(rows_out)} records — every panel",
        "indicator × district at its latest observed year, with value,",
        "rank, n, percentile, region/national averages and simple",
        "means, index, peer group/n/median, weight method and polarity.",
        "`data/benchmarking.json`: method summary, peer membership,",
        "per-indicator weight/polarity/latest year. The profile",
        "recomputes the same figures client-side from the panel;",
        "`scripts/check_site.py` recomputes the CSV independently.", "",
        "## Example (Nukus city, latest year per indicator)", "",
        "| Indicator | Year | Value | Rank | Percentile | Region avg | National avg | Index | Peer median |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in ex:
        lines.append(
            f"| {r['indicator_id']} | {r['year']} | {r['value']:,.2f} | "
            f"{r['rank']}/{r['n_districts']} | {r['percentile']:.0f} | "
            f"{r['region_average']:,.2f} | {r['national_average']:,.2f} | "
            f"{r['index_national_100']:.0f} | {r['peer_median']:,.2f} |"
            if r["index_national_100"] is not None else
            f"| {r['indicator_id']} | {r['year']} | {r['value']:,.2f} | "
            f"{r['rank']}/{r['n_districts']} | {r['percentile']:.0f} | "
            f"{r['region_average']:,.2f} | {r['national_average']:,.2f} | "
            f"— | {r['peer_median']:,.2f} |")
    lines += ["", "## Limitations", "",
              "- Benchmarks describe position, not performance: a high",
              "  doctors-per-10,000 rank may reflect a regional hospital",
              "  serving neighbouring districts.",
              "- Peer groups use size and unit type only; they do not",
              "  control for geography, economy or age structure.",
              "- Latest years differ by indicator (e.g. housing stock",
              "  ends 2018); the year is always shown next to the value.",
              ""]
    (ROOT / "docs/BENCHMARKING.md").write_text("\n".join(lines),
                                               encoding="utf-8")
    print(f"benchmarking: {len(rows_out)} records, peer groups "
          + ", ".join(f"{g}={len(cs)}" for g, cs in groups.items())
          + f", registry {len(keep)} indicators")


if __name__ == "__main__":
    main()
