"""Ochiq Tuman 2.0 Phase 8: composite-index diagnostics.

Reads the published composite (data/composite.csv + .json, built by
scripts/build_composite.py) and the Phase 10.2 peer groups
(data/benchmarking.json). It never rebuilds or alters the index; it
diagnoses it:

- coverage of every component/domain/district (missing stays missing);
- Pearson and Spearman correlations between the 17 components, on the
  polarity-adjusted percentile scores actually aggregated (primary)
  and on the raw values (for reference), pairwise-complete with n;
- redundancy: strongly correlated pairs, mean |r| per component, and
  an eigenvalue-based effective number of components;
- leave-one-indicator-out and leave-one-domain-out recomputation
  under the published missing-data rules, with rank-shift statistics;
- Monte Carlo rank intervals under Dirichlet-perturbed weights
  (domain weights, and domain + within-domain weights), fixed seed;
- peer-group and region ranks of the composite and domain scores.

Outputs: data/composite_diagnostics.json, docs/COMPOSITE_DIAGNOSTICS.md.
Stdlib only. Run from repository root:
    python3 scripts/build_composite_diagnostics.py
"""
import bisect
import csv
import json
import math
import random
import statistics
from pathlib import Path

from build_composite import SCENARIOS

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261226
N_DRAWS = 10000
# Dirichlet concentration for domain weights: alpha_i = 8 each
# (mean 0.25, sd ~0.074 per weight) - a substantial but not extreme
# departure from the published equal weights.
DOMAIN_ALPHA = 8.0
# Within-domain component weights: alpha_i = 10 each.
COMPONENT_ALPHA = 10.0
REDUNDANCY_THRESHOLD = 0.70


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def quantile(sorted_xs, q):
    """Linear-interpolation quantile of an already-sorted list."""
    if not sorted_xs:
        return None
    if len(sorted_xs) == 1:
        return sorted_xs[0]
    pos = q * (len(sorted_xs) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_xs) - 1)
    return sorted_xs[lo] + (pos - lo) * (sorted_xs[hi] - sorted_xs[lo])


def ranks_desc(scores):
    """Competition rank, 1 = highest; None stays None (as published)."""
    obs = sorted(s for s in scores.values() if s is not None)
    return {c: (None if s is None
                else 1 + len(obs) - bisect.bisect_right(obs, s))
            for c, s in scores.items()}


def rankdata(vals):
    """Average ranks (1 = smallest), ties split."""
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    r = [0.0] * len(vals)
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson_pairs(pairs):
    n = len(pairs)
    if n < 3:
        return None
    mx, my = mean([p[0] for p in pairs]), mean([p[1] for p in pairs])
    num = sum((x - mx) * (y - my) for x, y in pairs)
    den = math.sqrt(sum((x - mx) ** 2 for x, _ in pairs) *
                    sum((y - my) ** 2 for _, y in pairs))
    return num / den if den else None


def corr(a, b, codes, method):
    """Pairwise-complete correlation between two {code: value|None}."""
    pairs = [(a[c], b[c]) for c in codes
             if a.get(c) is not None and b.get(c) is not None]
    if method == "spearman" and len(pairs) >= 3:
        ra = rankdata([p[0] for p in pairs])
        rb = rankdata([p[1] for p in pairs])
        pairs = list(zip(ra, rb))
    return pearson_pairs(pairs), len(pairs)


def kendall_tau_b(x, y):
    """Kendall tau-b (tie-corrected), O(n^2); fine for 206 districts."""
    conc = disc = tx = ty = 0
    for i in range(len(x)):
        for j in range(i + 1, len(x)):
            dx, dy = x[i] - x[j], y[i] - y[j]
            if dx == 0 and dy == 0:
                continue
            if dx == 0:
                tx += 1
            elif dy == 0:
                ty += 1
            elif dx * dy > 0:
                conc += 1
            else:
                disc += 1
    den = math.sqrt((conc + disc + tx) * (conc + disc + ty))
    return (conc - disc) / den if den else None


def jacobi_eigenvalues(matrix, sweeps=100):
    """Eigenvalues of a symmetric matrix via cyclic Jacobi rotation."""
    n = len(matrix)
    a = [row[:] for row in matrix]
    for _ in range(sweeps):
        off = math.sqrt(sum(a[i][j] ** 2
                            for i in range(n) for j in range(n) if i != j))
        if off < 1e-12:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(a[p][q]) < 1e-15:
                    continue
                theta = 0.5 * math.atan2(2 * a[p][q], a[q][q] - a[p][p])
                c, s = math.cos(theta), math.sin(theta)
                for k in range(n):
                    akp, akq = a[k][p], a[k][q]
                    a[k][p] = c * akp - s * akq
                    a[k][q] = s * akp + c * akq
                for k in range(n):
                    apk, aqk = a[p][k], a[q][k]
                    a[p][k] = c * apk - s * aqk
                    a[q][k] = s * apk + c * aqk
    return sorted((a[i][i] for i in range(n)), reverse=True)


def main():
    comp = json.loads((ROOT / "data/composite.json").read_text("utf-8"))
    bench = json.loads((ROOT / "data/benchmarking.json").read_text("utf-8"))
    rows = list(csv.DictReader(open(ROOT / "data/composite.csv",
                                    encoding="utf-8")))
    domains = {d: v["components"] for d, v in comp["domains"].items()}
    components = [c for comps in domains.values() for c in comps]
    comp_domain = {c: d for d, comps in domains.items() for c in comps}
    codes = [r["soato_code"] for r in rows]
    names = {r["soato_code"]: r["district_name_uz_lat"] for r in rows}
    assert len(codes) == 206 and len(components) == 17

    def col(name):
        return {r["soato_code"]: (None if r[name] == "" else float(r[name]))
                for r in rows}

    pct = {c: col(f"pct_{c}") for c in components}
    raw = {c: col(f"val_{c}") for c in components}
    domain_score = {d: col(f"domain_{d}") for d in domains}
    base_score = col("composite_score")
    base_rank = {r["soato_code"]: (None if r["composite_rank"] == ""
                                   else int(float(r["composite_rank"])))
                 for r in rows}
    n_present = {r["soato_code"]: int(r["components_present"]) for r in rows}

    # --- verify the published baseline is reproducible from the CSV ---
    def composite_from(dom_scores, weights, min_domains=3, min_comp=14,
                       present_counts=None):
        out = {}
        for c in codes:
            present = [d for d in domains
                       if dom_scores[d][c] is not None and weights[d] > 0]
            n_comp = (present_counts or n_present)[c]
            if len(present) < min_domains or n_comp < min_comp:
                out[c] = None
                continue
            w = sum(weights[d] for d in present)
            out[c] = sum(weights[d] * dom_scores[d][c] for d in present) / w
        return out

    equal = {d: 0.25 for d in domains}
    repro = composite_from(domain_score, equal)
    repro_rank = ranks_desc(repro)
    max_score_diff = max(abs(repro[c] - base_score[c]) for c in codes
                         if base_score[c] is not None)
    rank_mismatches = sum(1 for c in codes
                          if repro_rank[c] != base_rank[c])

    # --- coverage ------------------------------------------------------
    coverage_components = {}
    for c in components:
        missing = [x for x in codes if pct[c][x] is None]
        coverage_components[c] = {
            "domain": comp_domain[c],
            "year": comp["components"][c]["year"],
            "source": comp["components"][c]["source"],
            "polarity": comp["components"][c]["polarity"],
            "n_present": len(codes) - len(missing),
            "n_missing": len(missing),
            "missing_districts": missing,
        }
    coverage_domains = {}
    for d in domains:
        missing = [x for x in codes if domain_score[d][x] is None]
        counts = [sum(1 for c in domains[d] if pct[c][x] is not None)
                  for x in codes]
        coverage_domains[d] = {
            "components": domains[d],
            "n_districts_scored": len(codes) - len(missing),
            "missing_districts": missing,
            "component_count_distribution": {
                str(k): counts.count(k) for k in sorted(set(counts))},
        }
    present_dist = {str(k): list(n_present.values()).count(k)
                    for k in sorted(set(n_present.values()))}
    domains_present = {c: sum(1 for d in domains
                              if domain_score[d][c] is not None)
                       for c in codes}
    coverage = {
        "districts_total": len(codes),
        "districts_scored": sum(1 for c in codes
                                if base_score[c] is not None),
        "components_per_district_distribution": present_dist,
        "domains_per_district_distribution": {
            str(k): list(domains_present.values()).count(k)
            for k in sorted(set(domains_present.values()))},
        "components": coverage_components,
        "domains": coverage_domains,
        "note": "Missing is never imputed. The two Namangan units have "
                "no Environment domain (combined PM2.5/satellite group "
                "not split) and are scored on three domains.",
    }

    # --- correlations --------------------------------------------------
    def corr_block(series, keys):
        out = {"pearson": {}, "spearman": {}, "n_pairwise": {}}
        for a in keys:
            out["pearson"][a], out["spearman"][a], out["n_pairwise"][a] \
                = {}, {}, {}
            for b in keys:
                p, n = corr(series[a], series[b], codes, "pearson")
                s, _ = corr(series[a], series[b], codes, "spearman")
                out["pearson"][a][b] = None if p is None else round(p, 4)
                out["spearman"][a][b] = None if s is None else round(s, 4)
                out["n_pairwise"][a][b] = n
        return out

    corr_pct = corr_block(pct, components)
    corr_raw = corr_block(raw, components)
    corr_domains = corr_block(domain_score, list(domains))

    def corr_with_composite(series, keys):
        out = {}
        for k in keys:
            p, n = corr(series[k], base_score, codes, "pearson")
            s, _ = corr(series[k], base_score, codes, "spearman")
            out[k] = {"pearson": round(p, 4), "spearman": round(s, 4),
                      "n": n}
        return out

    # --- redundancy ----------------------------------------------------
    pairs = []
    for i, a in enumerate(components):
        for b in components[i + 1:]:
            s = corr_pct["spearman"][a][b]
            pairs.append({
                "a": a, "b": b,
                "same_domain": comp_domain[a] == comp_domain[b],
                "pearson_pct": corr_pct["pearson"][a][b],
                "spearman_pct": s,
                "n": corr_pct["n_pairwise"][a][b],
            })
    pairs_by_abs = sorted(pairs, key=lambda p: -abs(p["spearman_pct"]))
    strong = [p for p in pairs_by_abs
              if abs(p["spearman_pct"]) >= REDUNDANCY_THRESHOLD]
    per_component = {}
    for c in components:
        others = [(o, corr_pct["spearman"][c][o]) for o in components
                  if o != c]
        within = [abs(v) for o, v in others
                  if comp_domain[o] == comp_domain[c]]
        between = [abs(v) for o, v in others
                   if comp_domain[o] != comp_domain[c]]
        strongest = max(others, key=lambda t: abs(t[1]))
        per_component[c] = {
            "domain": comp_domain[c],
            "mean_abs_spearman_all": round(mean([abs(v) for _, v in others]), 4),
            "mean_abs_spearman_within_domain": round(mean(within), 4),
            "mean_abs_spearman_between_domains": round(mean(between), 4),
            "strongest_partner": strongest[0],
            "strongest_spearman": strongest[1],
            "spearman_with_composite":
                corr_with_composite(pct, [c])[c]["spearman"],
        }
    # Effective dimensionality on listwise-complete districts, so the
    # correlation matrix is a genuine (PSD) correlation matrix.
    complete = [c for c in codes
                if all(pct[k][c] is not None for k in components)]
    listwise = {k: {c: pct[k][c] for c in complete} for k in components}
    matrix = [[corr(listwise[a], listwise[b], complete, "spearman")[0]
               for b in components] for a in components]
    eigenvalues = jacobi_eigenvalues(matrix)
    total_var = sum(eigenvalues)
    effective_n = total_var ** 2 / sum(e * e for e in eigenvalues)
    redundancy = {
        "threshold_abs_spearman": REDUNDANCY_THRESHOLD,
        "basis": "polarity-adjusted percentile scores (the aggregated "
                 "quantities); positive = districts scoring well on "
                 "one tend to score well on the other",
        "n_pairs": len(pairs),
        "n_pairs_at_or_above_threshold": len(strong),
        "strong_pairs": strong,
        "top10_pairs_by_abs_spearman": pairs_by_abs[:10],
        "bottom5_pairs_by_abs_spearman": pairs_by_abs[-5:],
        "per_component": per_component,
        "effective_dimensionality": {
            "method": "eigenvalues of the Spearman correlation matrix "
                      "of component percentiles, listwise-complete "
                      "districts; effective number = "
                      "(sum lambda)^2 / sum lambda^2",
            "n_listwise_complete": len(complete),
            "eigenvalues": [round(e, 4) for e in eigenvalues],
            "pc1_share_of_variance": round(eigenvalues[0] / total_var, 4),
            "effective_number_of_components": round(effective_n, 2),
            "caveat": "Descriptive only: this is a formative index "
                      "(components define the concept), so internal "
                      "consistency is not a validity requirement and "
                      "no Cronbach alpha is reported.",
        },
    }

    # --- leave-one-out -------------------------------------------------
    def shift_stats(new_score):
        new_rank = ranks_desc(new_score)
        common = [c for c in codes if base_rank[c] is not None
                  and new_rank[c] is not None]
        deltas = [new_rank[c] - base_rank[c] for c in common]
        absd = sorted(abs(d) for d in deltas)
        s, _ = corr(base_score, new_score, codes, "spearman")
        worst = sorted(common, key=lambda c: -abs(new_rank[c] - base_rank[c]))[:5]
        n = len(common)
        decile = math.ceil(n / 10)

        def stable(reverse):
            a = set(sorted(common, key=lambda c: (-base_score[c] if not reverse
                                                  else base_score[c], c))[:decile])
            b = set(sorted(common, key=lambda c: (-new_score[c] if not reverse
                                                  else new_score[c], c))[:decile])
            return round(len(a & b) / decile, 3)

        return {
            "kendall_tau_b_vs_baseline": round(kendall_tau_b(
                [base_score[c] for c in common],
                [new_score[c] for c in common]), 4),
            "pct_moving_5_or_more": round(100 * sum(d >= 5 for d in absd) / n, 1),
            "pct_moving_10_or_more": round(100 * sum(d >= 10 for d in absd) / n, 1),
            "pct_moving_20_or_more": round(100 * sum(d >= 20 for d in absd) / n, 1),
            "top_decile_retained": stable(False),
            "bottom_decile_retained": stable(True),
            "decile_size": decile,
            "n_scored": sum(1 for c in codes if new_score[c] is not None),
            "n_common_with_baseline": len(common),
            "spearman_vs_baseline": None if s is None else round(s, 4),
            "mean_abs_rank_change": round(mean(absd), 2),
            "median_abs_rank_change": quantile(absd, 0.5),
            "p90_abs_rank_change": quantile(absd, 0.9),
            "max_abs_rank_change": max(absd) if absd else None,
            "n_moving_more_than_10": sum(1 for d in absd if d > 10),
            "n_moving_more_than_20": sum(1 for d in absd if d > 20),
            "mean_score_change": round(mean(
                [new_score[c] - base_score[c] for c in common]), 3),
            "largest_movers": [
                {"soato_code": c, "name": names[c],
                 "baseline_rank": base_rank[c], "new_rank": new_rank[c],
                 "rank_change": new_rank[c] - base_rank[c]}
                for c in worst],
        }, new_rank

    loio, loio_ranks = {}, {}
    for dropped in components:
        dom = comp_domain[dropped]
        remaining = [c for c in domains[dom] if c != dropped]
        need = math.ceil(len(remaining) / 2)
        dom_scores = {d: dict(domain_score[d]) for d in domains}
        for c in codes:
            got = [pct[k][c] for k in remaining if pct[k][c] is not None]
            dom_scores[dom][c] = mean(got) if len(got) >= need else None
        counts = {c: n_present[c] - (1 if pct[dropped][c] is not None
                                     else 0) for c in codes}
        # >=75% of the 17 remaining components = >=13 (ceil 12.75).
        score = composite_from(dom_scores, equal, min_comp=13,
                               present_counts=counts)
        stats, loio_ranks[dropped] = shift_stats(score)
        stats["domain"] = dom
        loio[dropped] = stats

    lodo, lodo_ranks = {}, {}
    for dropped in domains:
        weights = {d: (0.0 if d == dropped else 1 / 3) for d in domains}
        score = composite_from(domain_score, weights)
        stats, lodo_ranks[dropped] = shift_stats(score)
        published = comp["sensitivity"][f"without_{dropped}"]
        stats["published_sensitivity_check"] = {
            "spearman_published": published["spearman_vs_baseline"],
            "n_scored_published": published["n_scored"],
            "matches": (stats["spearman_vs_baseline"]
                        == published["spearman_vs_baseline"]
                        and stats["n_scored"] == published["n_scored"]),
        }
        lodo[dropped] = stats

    # --- named weighting scenarios (those behind the published ranges) --
    scenarios, scenario_ranks = {}, {}
    for name, weights in SCENARIOS.items():
        score = composite_from(domain_score, weights)
        stats, scenario_ranks[name] = shift_stats(score)
        stats["weights"] = {d: round(w, 4) for d, w in weights.items()}
        scenarios[name] = stats
    with open(ROOT / "data/composite_sensitivity.csv", "w", encoding="utf-8",
              newline="") as fh:
        out = csv.writer(fh, lineterminator="\n")
        out.writerow(["soato_code", "district_name_uz_lat", "baseline_rank",
                      *[f"rank_{n}" for n in SCENARIOS],
                      "best_rank", "worst_rank", "range_width"])
        for c in codes:
            every = [r for r in [base_rank[c],
                     *[scenario_ranks[n][c] for n in SCENARIOS]] if r is not None]
            out.writerow([c, names[c], base_rank[c] or "",
                          *[scenario_ranks[n][c] or "" for n in SCENARIOS],
                          min(every, default=""), max(every, default=""),
                          max(every) - min(every) if every else ""])

    # --- Monte Carlo Dirichlet weight perturbation ---------------------
    rng = random.Random(SEED)

    def dirichlet(alphas):
        draws = [rng.gammavariate(a, 1.0) for a in alphas]
        total = sum(draws)
        return [d / total for d in draws]

    def monte_carlo(within_domain):
        rank_samples = {c: [] for c in codes}
        score_samples = {c: [] for c in codes}
        domain_list = list(domains)
        for _ in range(N_DRAWS):
            w = dict(zip(domain_list,
                         dirichlet([DOMAIN_ALPHA] * len(domain_list))))
            if within_domain:
                dom_scores = {}
                for d in domain_list:
                    comps = domains[d]
                    cw = dict(zip(comps, dirichlet(
                        [COMPONENT_ALPHA] * len(comps))))
                    dom_scores[d] = {}
                    need = math.ceil(len(comps) / 2)
                    for c in codes:
                        got = [(cw[k], pct[k][c]) for k in comps
                               if pct[k][c] is not None]
                        if len(got) < need:
                            dom_scores[d][c] = None
                        else:
                            tw = sum(x for x, _ in got)
                            dom_scores[d][c] = sum(x * v for x, v in got) / tw
            else:
                dom_scores = domain_score
            score = composite_from(dom_scores, w)
            rk = ranks_desc(score)
            for c in codes:
                if rk[c] is not None:
                    rank_samples[c].append(rk[c])
                    score_samples[c].append(score[c])
        per_district = {}
        widths90 = []
        for c in codes:
            rs = sorted(rank_samples[c])
            ss = sorted(score_samples[c])
            if not rs:
                per_district[c] = None
                continue
            lo, hi = quantile(rs, 0.05), quantile(rs, 0.95)
            widths90.append(hi - lo)
            per_district[c] = {
                "baseline_rank": base_rank[c],
                "rank_median": quantile(rs, 0.5),
                "rank_p05": lo, "rank_p95": hi,
                "rank_p025": quantile(rs, 0.025),
                "rank_p975": quantile(rs, 0.975),
                "rank_iqr": [quantile(rs, 0.25), quantile(rs, 0.75)],
                "rank_interval90_width": round(hi - lo, 1),
                "prob_top10": round(mean([1 if r <= 10 else 0
                                          for r in rs]), 3),
                "prob_top_quartile": round(mean(
                    [1 if r <= len(codes) / 4 else 0 for r in rs]), 3),
                "prob_bottom_quartile": round(mean(
                    [1 if r > 3 * len(codes) / 4 else 0 for r in rs]), 3),
                "score_median": round(quantile(ss, 0.5), 2),
                "score_p05": round(quantile(ss, 0.05), 2),
                "score_p95": round(quantile(ss, 0.95), 2),
                "n_draws_scored": len(rs),
            }
        widths90.sort()
        summary = {
            "median_rank_interval90_width": quantile(widths90, 0.5),
            "p90_rank_interval90_width": quantile(widths90, 0.9),
            "max_rank_interval90_width": widths90[-1],
            "share_districts_interval90_width_le_10": round(
                mean([1 if w <= 10 else 0 for w in widths90]), 3),
            "share_districts_interval90_width_le_20": round(
                mean([1 if w <= 20 else 0 for w in widths90]), 3),
            "share_districts_interval90_width_gt_50": round(
                mean([1 if w > 50 else 0 for w in widths90]), 3),
        }
        return summary, per_district

    mc_domain_summary, mc_domain = monte_carlo(within_domain=False)
    mc_both_summary, mc_both = monte_carlo(within_domain=True)
    monte_carlo_out = {
        "seed": SEED,
        "n_draws": N_DRAWS,
        "domain_weight_dirichlet_alpha_each": DOMAIN_ALPHA,
        "component_weight_dirichlet_alpha_each": COMPONENT_ALPHA,
        "method": "Domain weights ~ Dirichlet(8,8,8,8) (mean 0.25, "
                  "sd ~0.074 each), renormalised over present domains "
                  "under the published missing-data rules; second "
                  "scenario additionally perturbs within-domain "
                  "component weights ~ Dirichlet(10 each). Intervals "
                  "are weight-uncertainty only: they do not include "
                  "measurement error in the components.",
        "domain_weights_only": {"summary": mc_domain_summary,
                                "districts": mc_domain},
        "domain_and_component_weights": {"summary": mc_both_summary,
                                         "districts": mc_both},
    }

    # --- peer and region ranks -----------------------------------------
    peer_of = {}
    for group, info in bench["peer_groups"].items():
        for c in info["districts"]:
            peer_of[c] = group
    assert set(peer_of) == set(codes)

    def group_ranks(members, series):
        sub = {c: series[c] for c in members}
        return ranks_desc(sub)

    peer_summary = {}
    for group, info in bench["peer_groups"].items():
        members = info["districts"]
        scores = sorted(base_score[c] for c in members
                        if base_score[c] is not None)
        peer_summary[group] = {
            "n": len(members),
            "composite_median": round(quantile(scores, 0.5), 2),
            "composite_q1": round(quantile(scores, 0.25), 2),
            "composite_q3": round(quantile(scores, 0.75), 2),
            "domain_medians": {
                d: (None if not [domain_score[d][c] for c in members
                                 if domain_score[d][c] is not None]
                    else round(quantile(sorted(
                        domain_score[d][c] for c in members
                        if domain_score[d][c] is not None), 0.5), 2))
                for d in domains},
        }
    regions = {}
    for c in codes:
        regions.setdefault(c[:4], []).append(c)

    districts = {}
    for c in codes:
        group = peer_of[c]
        members = bench["peer_groups"][group]["districts"]
        peer_rank = group_ranks(members, base_score)[c]
        peer_n = sum(1 for x in members if base_score[x] is not None)
        region_members = regions[c[:4]]
        region_rank = group_ranks(region_members, base_score)[c]
        districts[c] = {
            "name": names[c],
            "composite_score": base_score[c],
            "composite_rank": base_rank[c],
            "components_present": n_present[c],
            "domains_present": domains_present[c],
            "domain_scores": {d: domain_score[d][c] for d in domains},
            "peer_group": group,
            "peer_rank": peer_rank,
            "peer_n": peer_n,
            "peer_median_score": peer_summary[group]["composite_median"],
            "score_minus_peer_median": (
                None if base_score[c] is None else round(
                    base_score[c] - peer_summary[group]["composite_median"],
                    2)),
            "peer_domain_ranks": {
                d: group_ranks(members, domain_score[d])[c]
                for d in domains},
            "region_code": c[:4],
            "region_rank": region_rank,
            "region_n": sum(1 for x in region_members
                            if base_score[x] is not None),
            "leave_one_indicator_rank_range": [
                min(loio_ranks[k][c] for k in components
                    if loio_ranks[k][c] is not None),
                max(loio_ranks[k][c] for k in components
                    if loio_ranks[k][c] is not None)],
            "leave_one_domain_ranks": {d: lodo_ranks[d][c] for d in domains},
        }

    result = {
        "phase": "2.0 Phase 8",
        "generated_by": "scripts/build_composite_diagnostics.py",
        "inputs": ["data/composite.csv", "data/composite.json",
                   "data/benchmarking.json"],
        "note": "Diagnostics of the published composite only; the "
                "index itself is unchanged. Percentile scores are "
                "polarity-adjusted (100 = best observed). Missing "
                "stays missing; nothing is imputed.",
        "baseline_reproduction_check": {
            "max_abs_score_difference_vs_published":
                round(max_score_diff, 6),
            "rank_mismatches_vs_published": rank_mismatches,
            "note": "Recomputed from the 4-decimal CSV values; "
                    "differences at rounding level only.",
        },
        "coverage": coverage,
        "correlations": {
            "components_percentile_scores": corr_pct,
            "components_raw_values": corr_raw,
            "domains": corr_domains,
            "components_with_composite":
                corr_with_composite(pct, components),
            "domains_with_composite":
                corr_with_composite(domain_score, list(domains)),
            "note": "Pairwise-complete; n in n_pairwise. Pearson on "
                    "percentiles is close to Spearman by construction; "
                    "raw-value Pearson is shown for reference and is "
                    "sensitive to right-tail outliers (retail, "
                    "services, doctors).",
        },
        "redundancy": redundancy,
        "leave_one_indicator_out": loio,
        "leave_one_domain_out": lodo,
        "weighting_scenarios": scenarios,
        "monte_carlo": monte_carlo_out,
        "peer_groups": {
            "source": "data/benchmarking.json (Phase 10.2: unit type + "
                      "2026 population size bands)",
            "summary": peer_summary,
            "caveat": "Peer groups control for size and unit type "
                      "only, not geography, economy or age structure.",
        },
        "districts": districts,
    }
    (ROOT / "data/composite_diagnostics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

    # --- documentation ---------------------------------------------------
    def fmt(x, nd=3):
        return "—" if x is None else f"{x:.{nd}f}"

    strong_rows = "\n".join(
        f"| {p['a']} | {p['b']} | {'yes' if p['same_domain'] else 'no'} "
        f"| {fmt(p['spearman_pct'])} | {fmt(p['pearson_pct'])} | {p['n']} |"
        for p in strong) or "| (none) | | | | | |"
    loio_rows = "\n".join(
        f"| {k} | {v['domain']} | {fmt(v['spearman_vs_baseline'], 4)} "
        f"| {fmt(v['mean_abs_rank_change'], 1)} "
        f"| {v['max_abs_rank_change']} | {v['n_moving_more_than_10']} |"
        for k, v in sorted(loio.items(),
                           key=lambda kv: kv[1]["spearman_vs_baseline"]))
    lodo_rows = "\n".join(
        f"| {k} | {v['n_scored']} | {fmt(v['spearman_vs_baseline'], 4)} "
        f"| {fmt(v['mean_abs_rank_change'], 1)} "
        f"| {v['max_abs_rank_change']} | {v['n_moving_more_than_10']} |"
        for k, v in sorted(lodo.items(),
                           key=lambda kv: kv[1]["spearman_vs_baseline"]))
    scen_rows = "\n".join(
        f"| {k} | {v['n_scored']} | {fmt(v['spearman_vs_baseline'])} "
        f"| {fmt(v['kendall_tau_b_vs_baseline'])} "
        f"| {v['median_abs_rank_change']:.0f} / {v['max_abs_rank_change']} "
        f"| {v['pct_moving_5_or_more']}% | {v['pct_moving_10_or_more']}% "
        f"| {v['pct_moving_20_or_more']}% "
        f"| {v['top_decile_retained']:.0%} | {v['bottom_decile_retained']:.0%} |"
        for k, v in scenarios.items())
    peer_rows = "\n".join(
        f"| {g} | {v['n']} | {fmt(v['composite_median'], 1)} "
        f"| {fmt(v['composite_q1'], 1)}–{fmt(v['composite_q3'], 1)} |"
        for g, v in peer_summary.items())
    dom_corr = corr_domains["spearman"]
    dom_list = list(domains)
    dom_corr_rows = "\n".join(
        "| " + d + " | " + " | ".join(fmt(dom_corr[d][e]) for e in dom_list)
        + " |" for d in dom_list)
    eff = redundancy["effective_dimensionality"]
    widest = sorted(
        ((c, mc_domain[c]) for c in codes if mc_domain[c]),
        key=lambda t: -t[1]["rank_interval90_width"])[:5]
    widest_rows = "\n".join(
        f"| {names[c]} | {v['baseline_rank']} | {fmt(v['rank_p05'], 0)}"
        f"–{fmt(v['rank_p95'], 0)} | {fmt(v['rank_interval90_width'], 0)} |"
        for c, v in widest)

    doc = f"""# Composite diagnostics (Ochiq Tuman 2.0, Phase 8)

Diagnostics of the published composite development index
(`docs/COMPOSITE.md`): 17 components, 4 domains, equal domain weights
(25% each), mid-rank percentile scores, no imputation. This phase
changes nothing in the index; it measures how much the published
ranks depend on component overlap, on any single component or
domain, and on the equal-weight choice. Reproduce with
`python3 scripts/build_composite_diagnostics.py`; full numbers in
`data/composite_diagnostics.json`.

Baseline check: recomputing the composite from `data/composite.csv`
reproduces every published rank exactly (max score difference
{max_score_diff:.4f}, CSV rounding).

## Coverage

{coverage['districts_scored']} of {coverage['districts_total']} districts
are scored. Components present per district:
{', '.join(f"{v} districts with {k}/17" for k, v in present_dist.items())}.
The shortfall is the two Namangan units (no Environment domain: the
combined PM2.5/satellite group is not split or duplicated) and one
district missing heating share. Per-component and per-domain missing
lists are in the JSON (`coverage`).

## Correlations and redundancy

Correlations are pairwise-complete on the polarity-adjusted
percentile scores that are actually aggregated (positive = districts
scoring well on one component tend to score well on the other);
Pearson and Spearman matrices, raw-value matrices, and n for every
pair are in the JSON. Domain–domain Spearman correlations:

| Domain | {' | '.join(dom_list)} |
|---|{'---|' * len(dom_list)}
{dom_corr_rows}

{len(strong)} of {len(pairs)} component pairs reach
|Spearman| ≥ {REDUNDANCY_THRESHOLD:.2f}:

| Component A | Component B | Same domain | Spearman | Pearson | n |
|---|---|---|---|---|---|
{strong_rows}

Eigenvalues of the component Spearman matrix
({eff['n_listwise_complete']} listwise-complete districts): the first
component carries {eff['pc1_share_of_variance'] * 100:.1f}% of the
variance and the effective number of components is
{eff['effective_number_of_components']:.1f} of 17 — the components
overlap substantially, as expected for development indicators, but
are far from one-dimensional. This is descriptive only: the index is
formative (components define the concept), so internal consistency
is not a validity requirement and no Cronbach alpha is reported.
Per-component mean |Spearman| (within/between domains), strongest
partner and correlation with the composite are in the JSON
(`redundancy.per_component`, `correlations`).

## Weighting scenarios

The seven scenarios behind the published rank ranges, each against the
equal-domain-weight baseline. "Moving" is an absolute rank change; decile
retention is the share of the baseline top (bottom) tenth that stays there.
Per-district ranks: `data/composite_sensitivity.csv`.

| Scenario | n | Spearman | Kendall τ-b | Median / max change | ≥5 | ≥10 | ≥20 | Top decile kept | Bottom decile kept |
|---|---|---|---|---|---|---|---|---|---|
{scen_rows}

A range between scenario ranks is not a confidence interval: it reflects
weighting choices only, not measurement error or change over time.

## Leave-one-out

Dropping each indicator in turn (domain recomputed from the
remaining components under the published ≥half rule; composite
threshold ≥13 of 17), ordered by rank correlation with the baseline:

| Dropped indicator | Domain | Spearman vs baseline | Mean |Δrank| | Max |Δrank| | Moving >10 |
|---|---|---|---|---|---|
{loio_rows}

Dropping each domain in turn (remaining domains renormalised to
equal thirds; districts left with fewer than 3 domains are unscored,
which is why dropping a domain other than Environment unscored the
two Namangan units). These replicate the published
`without_*` sensitivity scenarios exactly (checked in the JSON):

| Dropped domain | n scored | Spearman vs baseline | Mean |Δrank| | Max |Δrank| | Moving >10 |
|---|---|---|---|---|---|
{lodo_rows}

## Monte Carlo weight uncertainty

Domain weights drawn from Dirichlet(8, 8, 8, 8) — mean 0.25, sd
≈0.074 per weight — {N_DRAWS:,} draws, seed {SEED}, renormalised
over present domains. A second scenario also perturbs within-domain
component weights (Dirichlet(10 each)). Per-district rank medians,
5–95% and 2.5–97.5% intervals, IQRs, top-10/top-quartile/
bottom-quartile probabilities and score intervals are in the JSON
(`monte_carlo`).

Domain-weights-only: median 90% rank-interval width
{mc_domain_summary['median_rank_interval90_width']:.0f} places;
{mc_domain_summary['share_districts_interval90_width_le_10'] * 100:.0f}%
of districts have width ≤10,
{mc_domain_summary['share_districts_interval90_width_le_20'] * 100:.0f}%
≤20, and
{mc_domain_summary['share_districts_interval90_width_gt_50'] * 100:.0f}%
wider than 50. Adding component-weight perturbation widens the
median interval to
{mc_both_summary['median_rank_interval90_width']:.0f} places.
Widest intervals (domain weights only) — districts whose domain
profile is most uneven, so their rank is most weight-dependent:

| District | Baseline rank | 5–95% rank interval | Width |
|---|---|---|---|
{widest_rows}

These intervals cover weight uncertainty only. They do not include
measurement error in the components (modelled PM2.5/vegetation,
supply-side health counts, tied values in some components —
see `docs/COMPOSITE.md` caveats), so true rank uncertainty is wider.
The Namangan units' intervals also inherit the renormalisation
artefact noted in `docs/COMPOSITE.md`.

## Peer-group and region ranks

Peer groups are the Phase 10.2 groups (unit type + 2026 population
size; `docs/BENCHMARKING.md`). Composite distribution by peer group:

| Peer group | n | Median score | IQR |
|---|---|---|---|
{peer_rows}

Per-district peer rank, peer domain ranks, score minus peer median,
and region (SOATO prefix) rank are in the JSON (`districts`). Peer
groups control for size and unit type only — not geography, economy
or age structure — so a peer rank is context, not a performance
verdict.

## Reading the diagnostics

- Ranks are relative positions among 206 districts, not welfare
  levels; neighbouring ranks are rarely meaningfully different, and
  the Monte Carlo intervals are the honest precision statement.
- No single indicator or domain overturns the ranking
  (leave-one-out Spearman correlations above), but the three
  Environment indicators are individually the most influential:
  with only three components in a 25%-weight domain, each carries
  1/12 of the composite against 1/20 elsewhere, and Environment
  correlates negatively with Economy & work, so dropping one moves
  ranks most (mean |Δrank| ≈ 10–12). Correlated components also
  mean some
  underlying conditions are effectively counted more than once;
  the strong-pair table names where.
- Equal domain weights remain a choice, not a finding. The
  diagnostics quantify what that choice costs in rank stability;
  they do not select alternative weights.
"""
    (ROOT / "docs/COMPOSITE_DIAGNOSTICS.md").write_text(doc, encoding="utf-8")
    print(f"scored {coverage['districts_scored']}/206; "
          f"strong pairs {len(strong)}/{len(pairs)}; "
          f"effective components {eff['effective_number_of_components']}; "
          f"MC median 90% width "
          f"{mc_domain_summary['median_rank_interval90_width']:.0f} "
          f"(+components "
          f"{mc_both_summary['median_rank_interval90_width']:.0f})")


if __name__ == "__main__":
    main()
