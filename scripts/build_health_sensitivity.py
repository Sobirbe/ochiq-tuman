"""Health-domain sensitivity of the composite (scenarios H0-H6).

Recomputes the composite from the published component values with the health
domain altered; every other domain, weight and missing-data rule is unchanged.
Outputs data/health_sensitivity.json and .csv. Run after build_composite.py:
    python3 scripts/build_health_sensitivity.py
"""
import csv, json, math, statistics
from pathlib import Path

from build_composite import DOMAINS, percentile_scores, ranks, spearman
from build_composite_diagnostics import kendall_tau_b

ROOT = Path(__file__).resolve().parent.parent
H = ["doctors_rate", "beds_rate", "incidence_viral_hepatitis", "incidence_acute_intestinal"]
SCENARIOS = {
    "H0_current": ("Current four health indicators", {}),
    "H1_no_physicians": ("Without physician density", {"drop": ["doctors_rate"]}),
    "H2_no_beds": ("Without hospital beds", {"drop": ["beds_rate"]}),
    "H3_no_infrastructure": ("Without physicians and beds", {"drop": H[:2]}),
    "H4_no_incidence": ("Without both disease-incidence indicators", {"drop": H[2:]}),
    "H5_with_measles": ("Measles vaccination restored (2025)", {"add": "vaccination_measles"}),
    "H6_physicians_2024": ("Physician density for 2024 instead of 2025", {"year": {"doctors_rate": "2024"}}),
}


def main():
    panel = list(csv.DictReader(open(ROOT / "data/SIAT_panel.csv", encoding="utf-8")))
    rows = list(csv.DictReader(open(ROOT / "data/composite.csv", encoding="utf-8")))
    codes = [r["soato_code"] for r in rows]
    names = {r["soato_code"]: " ".join(r["district_name_uz_lat"].split()) for r in rows}
    polarity = {c: p for comps in DOMAINS.values() for c, _, _, p, _ in comps}
    polarity["vaccination_measles"] = 1
    value = {c: {r["soato_code"]: float(r[f"val_{c}"]) for r in rows if r[f"val_{c}"] != ""}
             for comps in DOMAINS.values() for c, *_ in comps}

    def panel_values(k, year):
        return {r["soato_code"]: float(r[k]) for r in panel if r["year"] == year and r[k] != ""}

    def run(change):
        domains = {d: [c for c, *_ in comps] for d, comps in DOMAINS.items()}
        health = [c for c in domains["health"] if c not in change.get("drop", [])]
        vals = dict(value)
        if "add" in change:
            health.append(change["add"])
            vals[change["add"]] = panel_values(change["add"], "2025")
        for k, year in change.get("year", {}).items():
            vals[k] = panel_values(k, year)
        domains["health"] = health
        pct = {c: percentile_scores(vals[c], polarity[c]) for d in domains.values() for c in d}
        need_total = math.ceil(.75 * sum(map(len, domains.values())))
        total, hs = {}, {}
        for code in codes:
            scores, present = {}, 0
            for d, comps in domains.items():
                got = [pct[c][code] for c in comps if code in pct[c]]
                present += len(got)
                if len(got) >= math.ceil(len(comps) / 2):
                    scores[d] = sum(got) / len(got)
            hs[code] = scores.get("health")
            total[code] = (sum(scores.values()) / len(scores)
                           if len(scores) >= 3 and present >= need_total else None)
        return total, hs

    base, base_health = run({})
    base_rank = ranks(base)
    published = {r["soato_code"]: int(r["composite_rank"]) for r in rows if r["composite_rank"]}
    mismatch = sum(base_rank[c] != published[c] for c in published)
    assert mismatch <= 2, f"H0 does not reproduce published ranks ({mismatch})"
    base_rank = {c: published.get(c) for c in codes}
    city = {c for c in codes if names[c].endswith("şahri") or c.startswith("1726")}
    summary, detail = {}, {c: {"soato_code": c, "district_name_uz_lat": names[c],
                               "settlement": "city" if c in city else "district"} for c in codes}
    for key, (label, change) in SCENARIOS.items():
        total, health = run(change)
        rank = ranks(total) if key != "H0_current" else base_rank
        common = [c for c in codes if rank[c] and base_rank[c]]
        moves = [rank[c] - base_rank[c] for c in common]
        hcommon = [c for c in codes if health[c] is not None and base_health[c] is not None]

        def group(members):
            m = [rank[c] - base_rank[c] for c in common if c in members]
            return {"n": len(m), "median_abs_change": statistics.median(map(abs, m)),
                    "mean_signed_change": round(statistics.mean(m), 2),
                    "n_up_10_or_more": sum(x <= -10 for x in m),
                    "n_down_10_or_more": sum(x >= 10 for x in m)}

        summary[key] = {
            "label": label,
            "n_scored": sum(v is not None for v in total.values()),
            "health_score_median_abs_change": round(statistics.median(
                abs(health[c] - base_health[c]) for c in hcommon), 2),
            "health_score_max_abs_change": round(max(
                abs(health[c] - base_health[c]) for c in hcommon), 2),
            "spearman": round(spearman(base, total), 4),
            "kendall_tau_b": round(kendall_tau_b([base[c] for c in common], [total[c] for c in common]), 4),
            "median_abs_rank_change": statistics.median(map(abs, moves)),
            "max_abs_rank_change": max(map(abs, moves)),
            "n_moving_10_or_more": sum(abs(m) >= 10 for m in moves),
            "cities": group(city),
            "districts": group(set(codes) - city),
            "regions": {r: group({c for c in codes if c.startswith(r)}) for r in sorted({c[:4] for c in codes})},
        }
        for c in codes:
            detail[c][f"health_{key}"] = "" if health[c] is None else round(health[c], 2)
            detail[c][f"rank_{key}"] = rank[c] or ""

    # physician series: what the source figures themselves show about 2025
    def num(r, k):
        return float(r[k]) if r[k] != "" else None
    by = {(r["soato_code"], r["year"]): r for r in panel}
    physicians = {}
    for label, members in (("cities", city), ("districts", set(codes) - city)):
        chg = []
        for c in members:
            a, b = by.get((c, "2024")), by.get((c, "2025"))
            if a and b and num(a, "doctors_count") and num(b, "doctors_count") is not None:
                chg.append(num(b, "doctors_count") / num(a, "doctors_count") - 1)
        physicians[label] = {"n": len(chg), "median_pct_change_count": round(100 * statistics.median(chg), 1),
                             "n_rise_over_20pct": sum(x > .2 for x in chg),
                             "n_fall_over_20pct": sum(x < -.2 for x in chg)}
    totals = {y: round(sum(num(r, "doctors_count") or 0 for r in panel if r["year"] == y))
              for y in ("2022", "2023", "2024", "2025")}

    out = {"generated_by": "scripts/build_health_sensitivity.py",
           "settlement_rule": "city = name ends in 'şahri' or Toşkent city district (SOATO 1726)",
           "h0_rank_mismatches_vs_published": mismatch,
           "physicians_2024_2025": physicians, "physicians_district_totals": totals,
           "scenarios": summary}
    (ROOT / "data/health_sensitivity.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(ROOT / "data/health_sensitivity.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, list(detail[codes[0]]), lineterminator="\n")
        w.writeheader()
        w.writerows(detail.values())
    print(json.dumps({k: {x: v[x] for x in v if x != "regions"} for k, v in summary.items()}, ensure_ascii=False))
    print(physicians, totals, mismatch)


if __name__ == "__main__":
    main()
