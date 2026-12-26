#!/usr/bin/env python3
"""Ochiq Tuman 2.0 Phase 10+11: advanced analysis (offline, stdlib only).

Phase 10: sigma/beta convergence with full OLS inference, inter-district
inequality (Gini/Theil/CV/p90-p10, between/within regions), location
quotients (only where additive totals make them meaningful), lagged
investment associations, demographic pressure.
Phase 11: queen-contiguity spatial weights from data/boundary_source.geojson,
global/local Moran's I with permutation inference and Benjamini-Hochberg FDR.

Outputs:
  data/advanced_analysis.json   all results (downloadable)
  data/spatial_weights.json     queen/rook adjacency (downloadable)
  docs/ADVANCED_ANALYSIS.md     methods + headline tables (generated)

Guardrails (project-wide): missing stays missing (never zero-filled);
regional/national values are never copied into districts; nominal series
enter only as within-year ratios or with year fixed effects; district
inequality is not household inequality; associations are not causal.
Administrative-break districts are excluded from headline long-window
estimates, with including-breaks sensitivities always reported alongside.

Usage: python3 scripts/build_advanced_analysis.py [--verify]
--verify rebuilds in memory, runs the verification suite, and compares
against the files on disk without writing.
"""
import csv
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS = ROOT / "docs"
SEED = 20261226
PERMUTATIONS = 1999

# --------------------------------------------------------------------------
# small numeric helpers (stdlib only; no numpy/scipy dependency)
# --------------------------------------------------------------------------

def clean(obj):
    """Round floats for output; map non-finite to None (never emit NaN)."""
    if isinstance(obj, float):
        if not math.isfinite(obj):
            return None
        if 0 < abs(obj) < 5e-7:  # keep tiny p-values from rounding to 0
            return float(f"{obj:.3g}")
        return round(obj, 6)
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean(v) for v in obj]
    return obj


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def quantile(sorted_xs, q):
    """Type-7 linear-interpolation quantile of an already-sorted list."""
    if not sorted_xs:
        return None
    if len(sorted_xs) == 1:
        return sorted_xs[0]
    pos = q * (len(sorted_xs) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_xs) - 1)
    return sorted_xs[lo] + (sorted_xs[hi] - sorted_xs[lo]) * (pos - lo)


def betainc_reg(a, b, x):
    """Regularized incomplete beta via continued fraction (Numerical Recipes)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1 - front * _betacf(b, a, 1 - x) / b


def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    if abs(d) < 1e-300:
        d = 1e-300
    d = 1 / d
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 3e-14:
            break
    return h


def t_pvalue(t, df):
    if df <= 0 or not math.isfinite(t):
        return None
    x = df / (df + t * t)
    return betainc_reg(df / 2, 0.5, x)


def t_crit_975(df):
    """Two-sided 95% t critical value by bisection on the CDF."""
    lo, hi = 0.0, 100.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if t_pvalue(mid, df) > 0.05:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def f_pvalue(f, d1, d2):
    if f is None or f < 0 or d1 <= 0 or d2 <= 0:
        return None
    return betainc_reg(d2 / 2, d1 / 2, d2 / (d2 + d1 * f))


def chi2_pvalue(x, df):
    """Upper tail of chi-square via regularized upper incomplete gamma."""
    if x < 0:
        return None
    a, xx = df / 2, x / 2
    if xx < a + 1:  # series for lower part
        ap, s, delta = a, 1.0 / a, 1.0 / a
        for _ in range(500):
            ap += 1
            delta *= xx / ap
            s += delta
            if abs(delta) < abs(s) * 1e-14:
                break
        lower = s * math.exp(-xx + a * math.log(xx) - math.lgamma(a)) if xx > 0 else 0.0
        return max(0.0, 1 - lower)
    tiny = 1e-300
    b, c, d = xx + 1 - a, 1 / tiny, 1 / (xx + 1 - a)
    h = d
    for i in range(1, 500):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-14:
            break
    return max(0.0, math.exp(-xx + a * math.log(xx) - math.lgamma(a)) * h)


def mat_inverse(a):
    n = len(a)
    aug = [row[:] + [1.0 if i == j else 0.0 for j in range(n)]
           for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[piv][col]) < 1e-14:
            raise ValueError("singular design matrix")
        aug[col], aug[piv] = aug[piv], aug[col]
        pv = aug[col][col]
        aug[col] = [v / pv for v in aug[col]]
        for r in range(n):
            if r != col and aug[r][col] != 0:
                factor = aug[r][col]
                aug[r] = [v - factor * w for v, w in zip(aug[r], aug[col])]
    return [row[n:] for row in aug]


def ols(y, X, names, clusters=None, nw_lag=None, df_adjust=0):
    """OLS with classical, HC1 (or cluster / Newey-West) inference.

    Returns a JSON-ready dict. df_adjust counts parameters absorbed by
    demeaning (district fixed effects) so residual df stays honest.
    """
    n, k = len(y), len(names)
    xtx = [[sum(X[i][a] * X[i][b] for i in range(n)) for b in range(k)]
           for a in range(k)]
    xty = [sum(X[i][a] * y[i] for i in range(n)) for a in range(k)]
    xtx_inv = mat_inverse(xtx)
    beta = [sum(xtx_inv[a][b] * xty[b] for b in range(k)) for a in range(k)]
    resid = [y[i] - sum(X[i][a] * beta[a] for a in range(k)) for i in range(n)]
    df = n - k - df_adjust
    ssr = sum(e * e for e in resid)
    ybar = mean(y)
    sst = sum((v - ybar) ** 2 for v in y)
    # SST around zero when there is no intercept (demeaned models): caller
    # passes already-demeaned y, so ybar ~ 0 and this is the within SST.
    r2 = 1 - ssr / sst if sst > 0 else None
    adj_r2 = (1 - (1 - r2) * (n - 1) / df) if (r2 is not None and df > 0) else None
    sigma2 = ssr / df if df > 0 else None

    def sandwich(meat):
        tmp = [[sum(meat[a][b] * xtx_inv[b][c] for b in range(k))
                for c in range(k)] for a in range(k)]
        return [[sum(xtx_inv[a][b] * tmp[b][c] for b in range(k))
                 for c in range(k)] for a in range(k)]

    # robust meat
    if clusters is not None:
        groups = defaultdict(list)
        for i, g in enumerate(clusters):
            groups[g].append(i)
        meat = [[0.0] * k for _ in range(k)]
        for idxs in groups.values():
            score = [sum(X[i][a] * resid[i] for i in idxs) for a in range(k)]
            for a in range(k):
                for b in range(k):
                    meat[a][b] += score[a] * score[b]
        g = len(groups)
        corr = (g / (g - 1)) * ((n - 1) / df) if g > 1 and df > 0 else 1.0
        robust_kind = f"cluster by district (G={g})"
    elif nw_lag:
        meat = [[0.0] * k for _ in range(k)]
        for lag in range(nw_lag + 1):
            w = 1 - lag / (nw_lag + 1)
            for i in range(lag, n):
                j = i - lag
                for a in range(k):
                    for b in range(k):
                        term = X[i][a] * resid[i] * X[j][b] * resid[j]
                        meat[a][b] += w * term if lag == 0 else w * (
                            term + X[j][a] * resid[j] * X[i][b] * resid[i])
        corr = n / df if df > 0 else 1.0
        robust_kind = f"Newey-West lag {nw_lag}"
    else:
        meat = [[sum(X[i][a] * X[i][b] * resid[i] ** 2 for i in range(n))
                 for b in range(k)] for a in range(k)]
        corr = n / df if df > 0 else 1.0  # HC1
        robust_kind = "HC1"
    robust_cov = [[v * corr for v in row] for row in sandwich(meat)]

    crit = t_crit_975(df) if df > 0 else None
    terms = []
    for a, name in enumerate(names):
        se = math.sqrt(sigma2 * xtx_inv[a][a]) if sigma2 is not None else None
        rse = math.sqrt(max(robust_cov[a][a], 0.0))
        t = beta[a] / se if se else None
        rt = beta[a] / rse if rse else None
        terms.append({
            "term": name, "estimate": beta[a], "se": se, "t": t,
            "p": t_pvalue(t, df) if t is not None else None,
            "ci95": [beta[a] - crit * se, beta[a] + crit * se]
                    if (se and crit) else None,
            "robust_se": rse, "robust_t": rt,
            "robust_p": t_pvalue(rt, df) if rt is not None else None,
            "robust_ci95": [beta[a] - crit * rse, beta[a] + crit * rse]
                           if crit else None,
        })
    # F test (all slopes; assumes first term may be intercept)
    f_stat = f_p = None
    if r2 is not None and k > 1 and df > 0 and r2 < 1:
        f_stat = (r2 / (k - 1)) / ((1 - r2) / df)
        f_p = f_pvalue(f_stat, k - 1, df)
    # diagnostics: Breusch-Pagan, Jarque-Bera, leverage / Cook's D, VIF
    diag = {}
    try:
        aux = ols_shallow([e * e for e in resid], X)
        lm = n * aux
        diag["breusch_pagan_lm"] = lm
        diag["breusch_pagan_p"] = chi2_pvalue(lm, k - 1) if k > 1 else None
    except Exception:
        diag["breusch_pagan_lm"] = diag["breusch_pagan_p"] = None
    m2 = mean([e * e for e in resid])
    if m2 and m2 > 0:
        skew = mean([e ** 3 for e in resid]) / m2 ** 1.5
        kurt = mean([e ** 4 for e in resid]) / m2 ** 2
        jb = n / 6 * (skew ** 2 + (kurt - 3) ** 2 / 4)
        diag.update({"resid_skewness": skew, "resid_kurtosis": kurt,
                     "jarque_bera": jb, "jarque_bera_p": chi2_pvalue(jb, 2)})
    hats, cooks = [], []
    for i in range(n):
        h = sum(X[i][a] * sum(xtx_inv[a][b] * X[i][b] for b in range(k))
                for a in range(k))
        hats.append(h)
        if sigma2 and h < 1:
            cooks.append((resid[i] ** 2 / (k * sigma2)) * (h / (1 - h) ** 2))
    diag["max_leverage"] = max(hats) if hats else None
    diag["max_cooks_d"] = max(cooks) if cooks else None
    diag["n_cooks_d_gt_4_over_n"] = sum(1 for c in cooks if c > 4 / n)
    if 2 < k <= 8:
        vif = {}
        for a in range(1, k):
            others = [[X[i][b] for b in range(k) if b != a] for i in range(n)]
            try:
                r2a = ols_shallow([X[i][a] for i in range(n)], others)
                vif[names[a]] = 1 / (1 - r2a) if r2a < 1 else None
            except Exception:
                vif[names[a]] = None
        diag["vif"] = vif
    return {
        "n": n, "k_params": k + df_adjust, "df_resid": df,
        "r_squared": r2, "adj_r_squared": adj_r2,
        "resid_se": math.sqrt(sigma2) if sigma2 is not None else None,
        "f_stat": f_stat, "f_p": f_p, "robust_se_kind": robust_kind,
        "terms": terms, "diagnostics": diag,
        "_resid": resid, "_beta": beta,
    }


def ols_shallow(y, X):
    """R-squared only (for BP / VIF auxiliary regressions)."""
    n, k = len(y), len(X[0])
    xtx = [[sum(X[i][a] * X[i][b] for i in range(n)) for b in range(k)]
           for a in range(k)]
    xty = [sum(X[i][a] * y[i] for i in range(n)) for a in range(k)]
    inv = mat_inverse(xtx)
    beta = [sum(inv[a][b] * xty[b] for b in range(k)) for a in range(k)]
    ssr = sum((y[i] - sum(X[i][a] * beta[a] for a in range(k))) ** 2
              for i in range(n))
    sst = sum((v - mean(y)) ** 2 for v in y)
    return 1 - ssr / sst if sst > 0 else 0.0


def public_model(model):
    return {k: v for k, v in model.items() if not k.startswith("_")}


def pearson(xs, ys):
    mx, my = mean(xs), mean(ys)
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    den = math.sqrt(sum((a - mx) ** 2 for a in xs) *
                    sum((b - my) ** 2 for b in ys))
    return num / den if den > 0 else None


def bh_fdr(pvals):
    """Benjamini-Hochberg q-values, aligned with input (None passes through)."""
    idx = [i for i, p in enumerate(pvals) if p is not None]
    m = len(idx)
    order = sorted(idx, key=lambda i: pvals[i])
    q = [None] * len(pvals)
    running = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        running = min(running, pvals[i] * m / rank)
        q[i] = min(running, 1.0)
    return q


# --------------------------------------------------------------------------
# data loading
# --------------------------------------------------------------------------

INDICATORS = {
    # id: (label_en, unit, nominal, source column or derived key)
    "population": ("Resident population", "people", False, "population"),
    "wage": ("Average monthly wage", "UZS, current prices", True, "wage"),
    "retail_pc": ("Retail turnover per capita", "UZS, current prices", True, "retail_pc"),
    "services_pc": ("Market services per capita", "UZS, current prices", True, "services_pc"),
    "industry_pc": ("Industrial production per capita (derived)",
                    "thousand UZS, current prices", True, "_industry_pc"),
    "investment_fixed_assets_pc": ("Fixed-asset investment per capita",
                                   "thousand UZS, current prices", True,
                                   "investment_fixed_assets_pc"),
    "doctors_rate": ("Doctors per 10,000 population", "per 10,000", False, "doctors_rate"),
    "beds_rate": ("Hospital beds per 10,000 population", "per 10,000", False, "beds_rate"),
    "water_share": ("Dwellings with drinking-water supply", "%", False, "water_share"),
    "sewage_share": ("Dwellings connected to sewage", "%", False, "_sewage_share"),
    "gas_share": ("Dwellings supplied with natural gas", "%", False, "_gas_share"),
    "unemployment": ("Unemployment rate", "%", False, "unemployment"),
    "enterprises_rate": ("Operating enterprises per 1,000 population",
                         "per 1,000", False, "enterprises_rate"),
}


def load_all():
    panel = {}          # (soato, year) -> row dict of floats/None
    with open(DATA / "SIAT_panel.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            vals = {}
            for col, v in row.items():
                if col in ("district_id", "soato_code", "district_name_uz_lat"):
                    vals[col] = v
                elif col == "year":
                    vals[col] = int(v)
                else:
                    vals[col] = float(v) if v not in ("", None) else None
            panel[(row["soato_code"], int(row["year"]))] = vals
    env = {}
    with open(DATA / "environment_official.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["spatial_support"] == "district_measured" and \
                    row["indicator_id"] in ("sewage_share", "gas_share"):
                env[(row["indicator_id"], row["geography_code"],
                     int(row["year"]))] = float(row["value"]) if row["value"] else None
    names = json.loads((DATA / "district_names.json").read_text(encoding="utf-8"))
    districts = {d["soato_code"]: d for d in names["districts"]}
    regions = {r["code"]: r for r in names["regions"]}
    crosswalk = json.loads((DATA / "admin_crosswalk.json").read_text(encoding="utf-8"))
    projections = {}
    with open(DATA / "population_projections.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["scenario"] == "central":
                projections[(row["soato_code"], int(row["year"]))] = float(row["value"])
    composite = {}
    with open(DATA / "composite.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            composite[row["soato_code"]] = float(row["composite_score"])
    return panel, env, districts, regions, crosswalk, projections, composite


def value(panel, env, ind, soato, year):
    col = INDICATORS[ind][3]
    row = panel.get((soato, year))
    if col == "_industry_pc":
        if row and row.get("industry_output") is not None and row.get("population"):
            return row["industry_output"] * 1e6 / row["population"]  # thousand UZS
        return None
    if col in ("_sewage_share", "_gas_share"):
        return env.get((col[1:], soato, year))
    return row.get(col) if row else None


def break_districts(crosswalk, start, end, method="events"):
    """Districts whose territory/identity changed in (start, end].

    method='events': every district named in an administrative event with
    effect_year in the window, except pure renames (the broad, headline
    exclusion). method='flagged': only the population-break districts in
    breaks_by_soato (the narrower Phase 10.1 rule, kept as sensitivity).
    """
    out = set()
    if method == "flagged":
        for soato, years in crosswalk["breaks_by_soato"].items():
            if any(start < y <= end for y in years):
                out.add(soato)
        return out
    for ev in crosswalk["events"]:
        if start < ev["effect_year"] <= end:
            for d in ev["districts"]:
                if d["role"] != "renamed":
                    out.add(d["soato_code"])
    return out


def district_label(districts, soato):
    d = districts.get(soato, {})
    return {"soato_code": soato, "name_en": d.get("name_en"),
            "name_uz_lat": d.get("name_uz_lat"),
            "region_code": d.get("region_code")}


# --------------------------------------------------------------------------
# inequality statistics
# --------------------------------------------------------------------------

def inequality_stats(pairs):
    """pairs: [(value, population_weight, soato)] with value >= 0, weight > 0.

    Weighted and unweighted Gini/CV, weighted Theil, unweighted quantiles.
    Returns None-valued fields where a statistic is undefined (mean 0,
    p10 0) rather than infinity.
    """
    pairs = [(x, w, s) for x, w, s in pairs if x is not None and w]
    n = len(pairs)
    if n == 0:
        return None
    xs = sorted(x for x, _, _ in pairs)
    W = sum(w for _, w, _ in pairs)
    mu_w = sum(w * x for x, w, _ in pairs) / W
    mu_u = mean(xs)

    def gini(weighted):
        pts = sorted(pairs, key=lambda t: t[0])
        tot_w = sum((w if weighted else 1.0) for _, w, _ in pts)
        tot_wx = sum((w if weighted else 1.0) * x for x, w, _ in pts)
        if tot_wx <= 0:
            return None
        cum, acc = 0.0, 0.0
        for x, w, _ in pts:
            ww = w if weighted else 1.0
            cum += ww
            acc += ww * x * (2 * cum - ww)
        return acc / (tot_w * tot_wx) - 1

    def cv(weighted):
        if weighted:
            if mu_w <= 0:
                return None
            var = sum(w * (x - mu_w) ** 2 for x, w, _ in pairs) / W
            return math.sqrt(var) / mu_w
        if mu_u <= 0:
            return None
        var = mean([(x - mu_u) ** 2 for x in xs])
        return math.sqrt(var) / mu_u

    theil = None
    if mu_w > 0:
        theil = sum((w / W) * (x / mu_w) * math.log(x / mu_w)
                    for x, w, _ in pairs if x > 0)
    p10, p50, p90 = quantile(xs, 0.1), quantile(xs, 0.5), quantile(xs, 0.9)
    top_k = max(1, math.ceil(n / 10))
    total = sum(xs)
    return {
        "n_districts": n, "population_covered": W,
        "mean_population_weighted": mu_w, "mean_unweighted": mu_u,
        "median_unweighted": p50, "p10_unweighted": p10, "p90_unweighted": p90,
        "p90_p10": (p90 / p10) if p10 and p10 > 0 else None,
        "gini_population_weighted": gini(True),
        "gini_unweighted": gini(False),
        "cv_population_weighted": cv(True),
        "cv_unweighted": cv(False),
        "theil_population_weighted": theil,
        "top_decile_share_pct_unweighted":
            100 * sum(xs[-top_k:]) / total if total > 0 else None,
        "min_value": xs[0], "max_value": xs[-1],
        "min_soato": min(pairs)[2], "max_soato": max(pairs)[2],
    }


def theil_decomposition(pairs_by_region):
    """Between/within-region decomposition of population-weighted Theil T.

    pairs_by_region: {region_code: [(value, weight, soato), ...]}.
    Identity between + within = total holds exactly (verified in --verify).
    """
    all_pairs = [p for ps in pairs_by_region.values() for p in ps]
    W = sum(w for _, w, _ in all_pairs)
    mu = sum(w * x for x, w, _ in all_pairs) / W
    if mu <= 0:
        return None
    between, within, region_rows = 0.0, 0.0, {}
    for code, ps in sorted(pairs_by_region.items()):
        Wr = sum(w for _, w, _ in ps)
        mur = sum(w * x for x, w, _ in ps) / Wr if Wr else 0.0
        tr = None
        if mur > 0:
            tr = sum((w / Wr) * (x / mur) * math.log(x / mur)
                     for x, w, _ in ps if x > 0)
            between += (Wr / W) * (mur / mu) * math.log(mur / mu)
            within += (Wr / W) * (mur / mu) * tr
        region_rows[code] = {"population": Wr, "mean": mur, "theil_within": tr,
                             "n_districts": len(ps)}
    total = between + within
    return {"theil_total": total, "theil_between_regions": between,
            "theil_within_regions": within,
            "between_share_pct": 100 * between / total if total > 0 else None,
            "regions": region_rows}


def build_inequality(panel, env, districts, regions):
    records, series = [], {}
    for ind in INDICATORS:
        years = sorted({y for (s, y) in panel
                        if value(panel, env, ind, s, y) is not None})
        series[ind] = []
        for year in years:
            by_region = defaultdict(list)
            for soato, d in districts.items():
                v = value(panel, env, ind, soato, year)
                row = panel.get((soato, year))
                pop = row.get("population") if row else None
                if v is not None and v >= 0 and pop:
                    by_region[d["region_code"]].append((v, pop, soato))
            all_pairs = [p for ps in by_region.values() for p in ps]
            if len(all_pairs) < 50:
                continue
            nat = inequality_stats(all_pairs)
            decomp = theil_decomposition(by_region)
            rec = {"indicator": ind, "year": year, "geography": "national",
                   **nat,
                   "theil_between_regions": decomp["theil_between_regions"],
                   "theil_within_regions": decomp["theil_within_regions"],
                   "theil_between_share_pct": decomp["between_share_pct"],
                   "min_district": district_label(districts, nat["min_soato"]),
                   "max_district": district_label(districts, nat["max_soato"])}
            records.append(rec)
            series[ind].append(rec)
            for code, ps in sorted(by_region.items()):
                if len(ps) < 5:
                    continue
                st = inequality_stats(ps)
                records.append({
                    "indicator": ind, "year": year, "geography": "region",
                    "region_code": code,
                    "region_name_en": regions[code]["name_en"],
                    **st,
                    "min_district": district_label(districts, st["min_soato"]),
                    "max_district": district_label(districts, st["max_soato"])})
    return records, series


# --------------------------------------------------------------------------
# sigma and beta convergence
# --------------------------------------------------------------------------

def sigma_convergence(panel, env, districts, crosswalk, series):
    out = []
    metrics = ["gini_population_weighted", "cv_population_weighted",
               "theil_population_weighted", "p90_p10"]
    for ind, recs in series.items():
        usable = [r for r in recs if r["n_districts"] >= 180]
        if len(usable) < 5:
            continue
        entry = {"indicator": ind,
                 "window": [usable[0]["year"], usable[-1]["year"]],
                 "n_years": len(usable), "metrics": {}}
        for metric in metrics:
            pts = [(r["year"], r[metric]) for r in usable
                   if r.get(metric) is not None and r[metric] > 0]
            if len(pts) < 5:
                continue
            ys = [math.log(v) if metric == "p90_p10" else v for _, v in pts]
            X = [[1.0, yr - 2000] for yr, _ in pts]
            model = ols(ys, X, ["intercept", "year"], nw_lag=1)
            entry["metrics"][metric] = {
                "transform": "log" if metric == "p90_p10" else "level",
                "first_year": pts[0][0], "first_value": pts[0][1],
                "last_year": pts[-1][0], "last_value": pts[-1][1],
                "change": pts[-1][1] - pts[0][1],
                "series": [{"year": yr, "value": v, "n_districts":
                            next(r["n_districts"] for r in usable
                                 if r["year"] == yr)} for yr, v in pts],
                "ols_slope_on_year": public_model(model),
                "note": "Robust SE is Newey-West lag 1; with few annual "
                        "observations sigma slopes are descriptive, and "
                        "changing district composition can move dispersion "
                        "(see balanced-panel sensitivity for the Gini).",
            }
        # balanced-panel sensitivity for the weighted Gini: districts present
        # in every year of the window with no administrative break inside it
        y0, y1 = usable[0]["year"], usable[-1]["year"]
        breaks = break_districts(crosswalk, y0, y1, "events")
        balanced = [s for s in districts if s not in breaks and all(
            value(panel, env, ind, s, y) is not None and
            (panel.get((s, y)) or {}).get("population")
            for y in range(y0, y1 + 1))]
        if len(balanced) >= 50:
            pts = []
            for y in range(y0, y1 + 1):
                pairs = [(value(panel, env, ind, s, y),
                          panel[(s, y)]["population"], s) for s in balanced]
                st = inequality_stats(pairs)
                if st and st["gini_population_weighted"] is not None:
                    pts.append((y, st["gini_population_weighted"]))
            if len(pts) >= 5:
                model = ols([v for _, v in pts],
                            [[1.0, y - 2000] for y, _ in pts],
                            ["intercept", "year"], nw_lag=1)
                entry["balanced_panel_gini_sensitivity"] = {
                    "n_districts": len(balanced),
                    "excluded_break_districts": len(breaks),
                    "first_value": pts[0][1], "last_value": pts[-1][1],
                    "series": [{"year": y, "value": v} for y, v in pts],
                    "ols_slope_on_year": public_model(model)}
        out.append(entry)
    return out


def beta_regression(panel, env, districts, crosswalk, ind, start, end,
                    exclude_method=None, region_fe=False):
    """Annualised log growth on log initial level (absolute beta convergence)."""
    excluded = (break_districts(crosswalk, start, end, exclude_method)
                if exclude_method else set())
    rows = []
    for soato, d in districts.items():
        if soato in excluded:
            continue
        v0 = value(panel, env, ind, soato, start)
        v1 = value(panel, env, ind, soato, end)
        if v0 and v1 and v0 > 0 and v1 > 0:
            rows.append((soato, d["region_code"], math.log(v0),
                         math.log(v1 / v0) / (end - start)))
    if len(rows) < 30:
        return None
    y = [r[3] for r in rows]
    if region_fe:
        codes = sorted({r[1] for r in rows})
        X = [[1.0, r[2]] + [1.0 if r[1] == c else 0.0 for c in codes[1:]]
             for r in rows]
        names = ["intercept", "log_initial_level"] + \
                [f"region_{c}" for c in codes[1:]]
    else:
        X = [[1.0, r[2]] for r in rows]
        names = ["intercept", "log_initial_level"]
    model = ols(y, X, names)
    slope = model["terms"][1]
    T = end - start
    speed = half_life = None
    if 1 + slope["estimate"] * T > 0:
        speed = -math.log(1 + slope["estimate"] * T) / T
        half_life = math.log(2) / speed if speed > 0 else None
    return {"window": [start, end], "years": T, "n_districts": len(rows),
            "exclusion": exclude_method or "none",
            "n_excluded_break_districts": len(excluded),
            "excluded_soato": sorted(excluded),
            "region_fixed_effects": region_fe,
            "slope": slope, "implied_speed_per_year": speed,
            "implied_half_life_years": half_life,
            "model": public_model(model)}


def beta_convergence(panel, env, districts, crosswalk, series):
    out = []
    for ind, recs in series.items():
        usable = [r for r in recs if r["n_districts"] >= 180]
        if len(usable) < 2:
            continue
        y0, y1 = usable[0]["year"], usable[-1]["year"]
        windows = {"full": (y0, y1)}
        if y1 - 5 > y0:
            windows["recent_5y"] = (y1 - 5, y1)
        entry = {"indicator": ind, "windows": {}}
        for wname, (a, b) in windows.items():
            entry["windows"][wname] = {
                "headline_exclude_event_breaks": beta_regression(
                    panel, env, districts, crosswalk, ind, a, b, "events"),
                "sensitivity_include_all": beta_regression(
                    panel, env, districts, crosswalk, ind, a, b, None),
                "sensitivity_exclude_flagged_only": beta_regression(
                    panel, env, districts, crosswalk, ind, a, b, "flagged"),
            }
            if wname == "full":
                entry["windows"][wname]["conditional_region_fe"] = \
                    beta_regression(panel, env, districts, crosswalk, ind,
                                    a, b, "events", region_fe=True)
        out.append(entry)
    return out


# --------------------------------------------------------------------------
# location quotients
# --------------------------------------------------------------------------

LQ_SECTORS = {
    # additive district totals only; scale converts to the stated unit
    "industry_output": ("Industrial production", "billion UZS, current prices", 1.0),
    "construction_output": ("Construction works", "billion UZS, current prices", 1.0),
    "market_services_output": ("Market services output", "billion UZS, current prices", 1.0),
    "investment_fixed_assets": ("Fixed-asset investment (expenditure, not output)",
                                "billion UZS, current prices", 1.0),
    "export_volume": ("Exports", "million USD", 1.0),
    "small_businesses_operating": ("Operating small businesses", "units", 1.0),
    "doctors_count": ("Doctors", "people", 1.0),
    "hospital_beds": ("Hospital beds", "units", 1000.0),
}


def location_quotients(panel, districts, year=2025):
    """Population-referenced concentration quotients + 3-sector output mix.

    A textbook employment location quotient needs sector employment and total
    employment by district. The panel has total employment but no sector
    employment, and district agriculture output is an all-zero placeholder
    (excluded in Phase 8.2), so an employment LQ cannot be computed without
    inventing data. What is computed instead, and labelled as such:
      (1) concentration quotient = (sector total / district population) /
          (national sector total / national population) for additive totals;
      (2) output-mix LQ across the three measured output sectors that share
          a unit (industry, construction, market services; billion UZS,
          current prices, 2020+): (sector / 3-sector total in district) /
          (sector / 3-sector total nationally), plus a Krugman
          specialisation index. Gross output double-counts intermediates and
          the three sectors are not the whole economy, so this is a mix
          measure among measured sectors, not economic specialisation.
    """
    pop = {s: (panel.get((s, year)) or {}).get("population") for s in districts}
    sectors, district_rows = {}, {s: {"soato_code": s} for s in districts}
    for col, (label, unit, scale) in LQ_SECTORS.items():
        vals = {}
        for s in districts:
            v = (panel.get((s, year)) or {}).get(col)
            if v is not None and pop[s]:
                vals[s] = v * scale
        nat_pc = sum(vals.values()) / sum(pop[s] for s in vals)
        lqs = {s: (vals[s] / pop[s]) / nat_pc for s in vals}
        ranked = sorted(lqs.items(), key=lambda kv: -kv[1])
        sectors[col] = {
            "label_en": label, "unit": unit, "year": year,
            "n_districts_observed": len(vals),
            "national_total_observed_districts": sum(vals.values()),
            "national_per_capita": nat_pc,
            "n_lq_above_1_25": sum(1 for v in lqs.values() if v > 1.25),
            "n_lq_below_0_75": sum(1 for v in lqs.values() if v < 0.75),
            "top5": [{**district_label(districts, s), "lq": v}
                     for s, v in ranked[:5]],
            "bottom5": [{**district_label(districts, s), "lq": v}
                        for s, v in ranked[-5:]][::-1],
        }
        for s in districts:
            district_rows[s][f"lq_{col}"] = lqs.get(s)

    mix_cols = ["industry_output", "construction_output", "market_services_output"]

    def mix(yr):
        rows = {}
        for s in districts:
            row = panel.get((s, yr)) or {}
            vals = [row.get(c) for c in mix_cols]
            if all(v is not None for v in vals) and sum(vals) > 0:
                rows[s] = vals
        nat = [sum(v[i] for v in rows.values()) for i in range(3)]
        nat_share = [x / sum(nat) for x in nat]
        out = {}
        for s, vals in rows.items():
            share = [x / sum(vals) for x in vals]
            out[s] = {
                "shares": dict(zip(mix_cols, share)),
                "lq": {c: (share[i] / nat_share[i] if nat_share[i] else None)
                       for i, c in enumerate(mix_cols)},
                "krugman_specialisation":
                    0.5 * sum(abs(share[i] - nat_share[i]) for i in range(3)),
                "three_sector_total_billion_uzs": sum(vals),
            }
        return out, nat_share

    mix_now, nat_share = mix(year)
    mix_2020, _ = mix(2020)
    for s in districts:
        district_rows[s]["output_mix"] = mix_now.get(s)
        district_rows[s].update(district_label(districts, s))
    ranked_k = sorted(mix_now.items(),
                      key=lambda kv: -kv[1]["krugman_specialisation"])
    return {
        "employment_location_quotient": {
            "available": False,
            "reason": "No sector employment by district in the published "
                      "panel (only total employment), and district "
                      "agriculture output is an all-zero placeholder "
                      "excluded in Phase 8.2. A textbook employment LQ "
                      "would require inventing sector counts, so it is "
                      "not computed. The two labelled substitutes below "
                      "use only additive published totals.",
        },
        "population_referenced_concentration_quotient": {
            "definition": "(sector total / district population) / "
                          "(national sector total / national population), "
                          "observed districts only; population-weighted "
                          "mean across districts is exactly 1.",
            "year": year, "sectors": sectors,
        },
        "three_sector_output_mix": {
            "definition": "LQ of each sector's share in the district's "
                          "industry+construction+market-services gross "
                          "output against the national share; Krugman index "
                          "= 0.5 * sum |district share - national share|.",
            "caveats": ["Gross output double-counts intermediate inputs; "
                        "shares are not value-added shares.",
                        "Agriculture, retail trade and other activities are "
                        "outside the three measured sectors; retail turnover "
                        "is excluded because it overlaps market services.",
                        "Current prices: relative sector prices affect "
                        "shares; within-year comparison only.",
                        "Market services start in 2020, so the mix cannot "
                        "be computed before 2020."],
            "year": year, "national_shares": dict(zip(mix_cols, nat_share)),
            "n_districts": len(mix_now),
            "most_specialised_top10": [
                {**district_label(districts, s),
                 "krugman_specialisation": v["krugman_specialisation"],
                 "lq": v["lq"]} for s, v in ranked_k[:10]],
            "least_specialised_bottom10": [
                {**district_label(districts, s),
                 "krugman_specialisation": v["krugman_specialisation"],
                 "lq": v["lq"]} for s, v in ranked_k[-10:]][::-1],
            "krugman_change_2020_to_year": {
                "n_districts_both_years": len(set(mix_now) & set(mix_2020)),
                "median_2020": quantile(sorted(
                    v["krugman_specialisation"] for v in mix_2020.values()), 0.5),
                "median_year": quantile(sorted(
                    v["krugman_specialisation"] for v in mix_now.values()), 0.5),
            },
        },
        "districts": [district_rows[s] for s in sorted(district_rows)],
    }


# --------------------------------------------------------------------------
# lagged investment associations
# --------------------------------------------------------------------------

INVESTMENT_OUTCOMES = {
    # outcome: (label, transform)  log = annualised log growth; pp = pp change/yr
    "wage": ("Average monthly wage (nominal)", "log"),
    "retail_pc": ("Retail turnover per capita (nominal)", "log"),
    "industry_pc": ("Industrial production per capita (nominal, derived)", "log"),
    "services_pc": ("Market services per capita (nominal)", "log"),
    "employed": ("Employment (people)", "log"),
    "unemployment": ("Unemployment rate", "pp"),
    "enterprises_rate": ("Enterprises per 1,000 population", "pp"),
}


def investment_associations(panel, env, districts, crosswalk):
    """Pooled district-year regressions of subsequent outcome growth on
    lagged log fixed-asset investment per capita.

    Spec A: year FE only. Spec B: + log baseline outcome, log population,
    unemployment, region FE, year FE. Spec C: district FE (within) + year FE
    + log baseline outcome. Standard errors clustered by district.
    Observations spanning an administrative break are dropped. These are
    associations: investment responds to expected growth and to one-off
    projects, nominal outcomes share price dynamics (year FE absorb the
    common part), and no instrument or experiment identifies a causal
    effect. Spec C's lagged-level control in a short panel carries Nickell
    bias and is shown as a within-district sensitivity only.
    """
    results = []
    region_codes = sorted({d["region_code"] for d in districts.values()})
    for outcome, (label, transform) in INVESTMENT_OUTCOMES.items():
        horizons = [1] if outcome == "services_pc" else [1, 3]
        for h in horizons:
            obs = []
            dropped_break = 0
            for soato, d in districts.items():
                for t in range(2010, 2026 - h + 1):
                    inv = (panel.get((soato, t)) or {}).get(
                        "investment_fixed_assets_pc")
                    y0 = value(panel, env, outcome, soato, t) \
                        if outcome in INDICATORS else \
                        (panel.get((soato, t)) or {}).get(outcome)
                    y1 = value(panel, env, outcome, soato, t + h) \
                        if outcome in INDICATORS else \
                        (panel.get((soato, t + h)) or {}).get(outcome)
                    pop = (panel.get((soato, t)) or {}).get("population")
                    unemp = (panel.get((soato, t)) or {}).get("unemployment")
                    if not inv or inv <= 0 or y0 is None or y1 is None \
                            or not pop or unemp is None:
                        continue
                    if transform == "log" and (y0 <= 0 or y1 <= 0):
                        continue
                    if soato in break_districts(crosswalk, t, t + h, "events"):
                        dropped_break += 1
                        continue
                    growth = (math.log(y1 / y0) / h if transform == "log"
                              else (y1 - y0) / h)
                    obs.append({"soato": soato, "region": d["region_code"],
                                "t": t, "growth": growth,
                                "log_inv_pc": math.log(inv),
                                "log_y0": math.log(y0) if y0 > 0 else None,
                                "y0": y0, "log_pop": math.log(pop),
                                "unemployment": unemp})
            if len(obs) < 200:
                continue
            years = sorted({o["t"] for o in obs})
            for spec in ("A_year_fe", "B_controls_region_year_fe",
                         "C_district_year_fe"):
                rows = [o for o in obs if o["log_y0"] is not None] \
                    if spec != "A_year_fe" else obs
                y = [o["growth"] for o in rows]
                clusters = [o["soato"] for o in rows]
                if spec == "A_year_fe":
                    X = [[1.0, o["log_inv_pc"]] +
                         [1.0 if o["t"] == yr else 0.0 for yr in years[1:]]
                         for o in rows]
                    names = ["intercept", "log_investment_pc_lagged"] + \
                            [f"year_{yr}" for yr in years[1:]]
                    model = ols(y, X, names, clusters=clusters)
                elif spec == "B_controls_region_year_fe":
                    X = [[1.0, o["log_inv_pc"], o["log_y0"], o["log_pop"],
                          o["unemployment"]] +
                         [1.0 if o["region"] == c else 0.0
                          for c in region_codes[1:]] +
                         [1.0 if o["t"] == yr else 0.0 for yr in years[1:]]
                         for o in rows]
                    names = ["intercept", "log_investment_pc_lagged",
                             "log_baseline_outcome", "log_population",
                             "unemployment_rate"] + \
                            [f"region_{c}" for c in region_codes[1:]] + \
                            [f"year_{yr}" for yr in years[1:]]
                    model = ols(y, X, names, clusters=clusters)
                else:
                    # district-demean y and regressors (incl. year dummies)
                    by_d = defaultdict(list)
                    for i, o in enumerate(rows):
                        by_d[o["soato"]].append(i)
                    base = [[o["log_inv_pc"], o["log_y0"]] +
                            [1.0 if o["t"] == yr else 0.0 for yr in years[1:]]
                            for o in rows]
                    Xd = [row[:] for row in base]
                    yd = y[:]
                    for idxs in by_d.values():
                        my = mean([y[i] for i in idxs])
                        for i in idxs:
                            yd[i] = y[i] - my
                        for a in range(len(base[0])):
                            ma = mean([base[i][a] for i in idxs])
                            for i in idxs:
                                Xd[i][a] = base[i][a] - ma
                    names = ["log_investment_pc_lagged",
                             "log_baseline_outcome"] + \
                            [f"year_{yr}" for yr in years[1:]]
                    model = ols(yd, Xd, names, clusters=clusters,
                                df_adjust=len(by_d))
                focal = next(t for t in model["terms"]
                             if t["term"] == "log_investment_pc_lagged")
                results.append({
                    "outcome": outcome, "outcome_label": label,
                    "outcome_transform": "annualised log growth" if
                    transform == "log" else "percentage-point change per year",
                    "horizon_years": h, "spec": spec,
                    "n_obs": len(rows),
                    "n_districts": len({o['soato'] for o in rows}),
                    "base_years": [years[0], years[-1]],
                    "dropped_break_spanning_obs": dropped_break,
                    "focal_coefficient": focal,
                    "effect_of_10pct_higher_investment_pc":
                        focal["estimate"] * math.log(1.1),
                    "model": public_model(model),
                })
    return results


# --------------------------------------------------------------------------
# demographic pressure
# --------------------------------------------------------------------------

def demographic_pressure(panel, env, districts, regions, crosswalk, projections):
    rows = []
    for soato, d in districts.items():
        def pv(col, yr):
            return (panel.get((soato, yr)) or {}).get(col)
        pop26, pop25 = pv("population", 2026), pv("population", 2025)
        kids26 = None
        if pv("kids_3_5", 2026) is not None and pv("kids_7_13", 2026) is not None:
            kids26 = pv("kids_3_5", 2026) + pv("kids_7_13", 2026)
        age65_26 = pv("age65_share", 2026)
        elderly26 = age65_26 / 100 * pop26 if (age65_26 is not None and pop26) else None
        emp25 = pv("employed", 2025)
        breaks = break_districts(crosswalk, 2016, 2026, "events")
        pop16 = pv("population", 2016)
        growth = None
        if pop16 and pop26 and soato not in breaks:
            growth = (pop26 / pop16) ** (1 / 10) - 1
        school_places_5y = sum(v for v in
                               (pv("commissioned_school_places", y)
                                for y in range(2021, 2026)) if v is not None)
        housing_5y = sum(v for v in
                         (pv("housing_commissioned_area", y)
                          for y in range(2021, 2026)) if v is not None)
        proj35 = projections.get((soato, 2035))
        rows.append({
            **district_label(districts, soato),
            "population_2026": pop26,
            "population_growth_cagr_2016_2026": growth,
            "admin_break_2017_2026": soato in breaks,
            "births_rate_2025": pv("births_rate", 2025),
            "net_migration_rate_2025": pv("net_migration", 2025),
            "age65_share_2026": age65_26,
            "children_3_13_share_2026":
                kids26 / pop26 if (kids26 is not None and pop26) else None,
            "children_3_13_per_employed":
                kids26 / emp25 if (kids26 is not None and emp25) else None,
            "elderly_per_employed":
                elderly26 / emp25 if (elderly26 is not None and emp25) else None,
            "dependency_proxy_per_employed":
                (kids26 + elderly26) / emp25
                if (kids26 is not None and elderly26 is not None and emp25)
                else None,
            "dependency_proxy_note": "children 3-13 (2026) + residents 65+ "
                "(2026 share x population), per employed person (2025); "
                "ages 0-2 and 14-17 are not in the panel, so this is a "
                "partial dependency proxy, not a dependency ratio.",
            "pupils_per_child_7_13_2024":
                pv("pupils_total", 2024) / pv("kids_7_13", 2024)
                if pv("pupils_total", 2024) and pv("kids_7_13", 2024) else None,
            "commissioned_school_places_2021_2025_per_1000_children_7_13":
                1000 * school_places_5y / pv("kids_7_13", 2025)
                if pv("kids_7_13", 2025) else None,
            "commissioned_housing_2021_2025_sqm_per_resident":
                1000 * housing_5y / pop25 if pop25 else None,
            "persons_per_dwelling_2018":
                pv("population", 2018) / pv("dwellings_total", 2018)
                if pv("population", 2018) and pv("dwellings_total", 2018)
                else None,
            "doctors_rate_2025": pv("doctors_rate", 2025),
            "beds_rate_2025": pv("beds_rate", 2025),
            "water_share_2025": pv("water_share", 2025),
            "sewage_share_2025": env.get(("sewage_share", soato, 2025)),
            "gas_share_2025": env.get(("gas_share", soato, 2025)),
            "projected_population_2035_central": proj35,
            "projected_additional_residents_2026_2035":
                proj35 - pop26 if (proj35 and pop26) else None,
            "projected_growth_2026_2035_pct":
                100 * (proj35 / pop26 - 1) if (proj35 and pop26) else None,
        })
    # percentile ranks + top-quintile pressure flag count (not a composite)
    pressure_vars = ["children_3_13_share_2026", "dependency_proxy_per_employed",
                     "births_rate_2025", "population_growth_cagr_2016_2026"]
    for var in pressure_vars + ["age65_share_2026", "elderly_per_employed"]:
        vals = sorted(r[var] for r in rows if r[var] is not None)
        for r in rows:
            if r[var] is None:
                r[f"pct_{var}"] = None
            else:
                below = sum(1 for v in vals if v < r[var])
                equal = sum(1 for v in vals if v == r[var])
                r[f"pct_{var}"] = 100 * (below + 0.5 * equal) / len(vals)
    for r in rows:
        flags = [v for v in pressure_vars
                 if r[f"pct_{v}"] is not None and r[f"pct_{v}"] >= 80]
        r["top_quintile_pressure_flags"] = flags
        r["n_top_quintile_pressure_flags"] = len(flags)

    def weighted(rows_subset, var, weight="population_2026"):
        pts = [(r[var], r[weight]) for r in rows_subset
               if r[var] is not None and r[weight]]
        return sum(v * w for v, w in pts) / sum(w for _, w in pts) if pts else None

    region_rows = []
    for code in sorted(regions):
        sub = [r for r in rows if r["region_code"] == code]
        region_rows.append({
            "region_code": code, "region_name_en": regions[code]["name_en"],
            "n_districts": len(sub),
            "population_2026": sum(r["population_2026"] or 0 for r in sub),
            **{var: weighted(sub, var) for var in
               ["children_3_13_share_2026", "age65_share_2026",
                "births_rate_2025", "dependency_proxy_per_employed",
                "water_share_2025", "sewage_share_2025",
                "doctors_rate_2025", "projected_growth_2026_2035_pct"]},
            "projected_additional_residents_2026_2035": sum(
                r["projected_additional_residents_2026_2035"] or 0 for r in sub),
        })
    national = {
        "population_2026": sum(r["population_2026"] or 0 for r in rows),
        **{var: weighted(rows, var) for var in
           ["children_3_13_share_2026", "age65_share_2026", "births_rate_2025",
            "dependency_proxy_per_employed", "water_share_2025",
            "sewage_share_2025", "doctors_rate_2025",
            "projected_growth_2026_2035_pct"]},
        "projected_additional_residents_2026_2035": sum(
            r["projected_additional_residents_2026_2035"] or 0 for r in rows),
        "n_districts_with_3plus_pressure_flags":
            sum(1 for r in rows if r["n_top_quintile_pressure_flags"] >= 3),
    }
    # correlations among pressure variables and service outcomes (2025/26)
    corr_vars = pressure_vars + ["age65_share_2026", "water_share_2025",
                                 "sewage_share_2025", "doctors_rate_2025"]
    correlations = {}
    for a in corr_vars:
        correlations[a] = {}
        for b in corr_vars:
            pts = [(r[a], r[b]) for r in rows
                   if r[a] is not None and r[b] is not None]
            correlations[a][b] = {"r": pearson([p[0] for p in pts],
                                               [p[1] for p in pts]),
                                  "n": len(pts)}
    # service-level associations: outcome ~ child share + age65 + log pop + region FE
    associations = []
    region_codes = sorted(regions)
    for outcome, log_out in [("water_share_2025", False),
                             ("sewage_share_2025", False),
                             ("doctors_rate_2025", False),
                             ("beds_rate_2025", False)]:
        sub = [r for r in rows if r[outcome] is not None
               and r["children_3_13_share_2026"] is not None
               and r["age65_share_2026"] is not None and r["population_2026"]]
        y = [r[outcome] for r in sub]
        X = [[1.0, r["children_3_13_share_2026"] * 100, r["age65_share_2026"],
              math.log(r["population_2026"])] +
             [1.0 if r["region_code"] == c else 0.0 for c in region_codes[1:]]
             for r in sub]
        names = ["intercept", "children_3_13_share_pp", "age65_share_pp",
                 "log_population"] + [f"region_{c}" for c in region_codes[1:]]
        model = ols(y, X, names)
        associations.append({"outcome": outcome, "n_districts": len(sub),
                             "model": public_model(model),
                             "note": "Cross-sectional association within "
                                     "regions; not a causal effect of "
                                     "demographic structure on services."})
    highest = sorted(rows, key=lambda r: -r["n_top_quintile_pressure_flags"])[:15]
    return {
        "definitions": {
            "children_3_13_share_2026": "(children aged 3-5 + 7-13) / "
                "population, 2026; ages 0-2, 6 and 14-17 are not published "
                "at district level in the panel.",
            "dependency_proxy_per_employed": "See per-district note; partial "
                "proxy only.",
            "pressure_flags": "Count of four pressure variables "
                "(child share, dependency proxy, births rate, 2016-2026 "
                "population CAGR excluding break districts) in their top "
                "national quintile. A transparent count, not a weighted "
                "composite index.",
            "projections": "Phase 10.0 central trend projection (not "
                "observed, not cohort-component); no age structure is "
                "projected, so future child/elderly pressure cannot be "
                "derived from it.",
        },
        "national": national, "regions": region_rows,
        "correlations": correlations, "service_associations": associations,
        "highest_pressure_flag_districts": [
            {k: r[k] for k in ("soato_code", "name_en", "name_uz_lat",
                               "region_code", "n_top_quintile_pressure_flags",
                               "top_quintile_pressure_flags",
                               "children_3_13_share_2026", "births_rate_2025",
                               "population_growth_cagr_2016_2026",
                               "dependency_proxy_per_employed")}
            for r in highest],
        "districts": rows,
    }


# --------------------------------------------------------------------------
# Phase 11: spatial weights and Moran's I
# --------------------------------------------------------------------------

def build_weights(districts):
    """Queen/rook contiguity from boundary_source.geojson (205 map groups).

    Queen: boundaries touch at at least one point. Detected by segment-level
    intersection (shared vertices, T-junctions and point touches), not just
    shared vertices, because the planar partition inserts vertices on one
    side of some borders. Rook: shared boundary length > 0 (collinear
    overlap of boundary segments). Sokh district (1730226) is an exclave
    surrounded by Kyrgyzstan and correctly has no Uzbek neighbour.
    Namangan city + Namangan district form one combined map group
    (1714401+1714212) and are never split.
    """
    gj = json.loads((DATA / "boundary_source.geojson").read_text(encoding="utf-8"))
    features = gj["features"]

    def rings(geom):
        if geom["type"] == "Polygon":
            return geom["coordinates"]
        return [r for poly in geom["coordinates"] for r in poly]

    segs = []
    for i, f in enumerate(features):
        for ring in rings(f["geometry"]):
            for a, b in zip(ring, ring[1:]):
                if a != b:
                    segs.append((i, a[0], a[1], b[0], b[1]))
    cell = 0.05
    grid = defaultdict(list)
    for si, (_, x1, y1, x2, y2) in enumerate(segs):
        for cx in range(int(math.floor(min(x1, x2) / cell)),
                        int(math.floor(max(x1, x2) / cell)) + 1):
            for cy in range(int(math.floor(min(y1, y2) / cell)),
                            int(math.floor(max(y1, y2) / cell)) + 1):
                grid[(cx, cy)].append(si)
    pairs = set()
    for lst in grid.values():
        for a in range(len(lst)):
            for b in range(a + 1, len(lst)):
                i, j = lst[a], lst[b]
                if segs[i][0] != segs[j][0]:
                    pairs.add((i, j) if i < j else (j, i))

    tol = 1e-9  # degrees (~0.1 mm); coordinates carry 7 decimal places

    def cross(ax, ay, bx, by, cx, cy):
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    def on_segment(ax, ay, bx, by, px, py):
        return (min(ax, bx) - tol <= px <= max(ax, bx) + tol and
                min(ay, by) - tol <= py <= max(ay, by) + tol)

    touch, shared_len = set(), defaultdict(float)
    for i, j in pairs:
        fi, x1, y1, x2, y2 = segs[i]
        fj, x3, y3, x4, y4 = segs[j]
        if (max(x1, x2) < min(x3, x4) - tol or max(x3, x4) < min(x1, x2) - tol
                or max(y1, y2) < min(y3, y4) - tol
                or max(y3, y4) < min(y1, y2) - tol):
            continue
        d1 = cross(x3, y3, x4, y4, x1, y1)
        d2 = cross(x3, y3, x4, y4, x2, y2)
        d3 = cross(x1, y1, x2, y2, x3, y3)
        d4 = cross(x1, y1, x2, y2, x4, y4)
        len_i = math.hypot(x2 - x1, y2 - y1)
        len_j = math.hypot(x4 - x3, y4 - y3)
        # perpendicular distances in degrees
        p1, p2 = d1 / len_j, d2 / len_j
        p3, p4 = d3 / len_i, d4 / len_i
        hit = False
        if ((p1 > tol) != (p2 > tol) and (p3 > tol) != (p4 > tol)
                and abs(p1) > tol and abs(p2) > tol
                and abs(p3) > tol and abs(p4) > tol):
            hit = True  # proper crossing (sliver overlap)
        if abs(p1) <= tol and on_segment(x3, y3, x4, y4, x1, y1):
            hit = True
        if abs(p2) <= tol and on_segment(x3, y3, x4, y4, x2, y2):
            hit = True
        if abs(p3) <= tol and on_segment(x1, y1, x2, y2, x3, y3):
            hit = True
        if abs(p4) <= tol and on_segment(x1, y1, x2, y2, x4, y4):
            hit = True
        if not hit:
            continue
        key = (min(fi, fj), max(fi, fj))
        touch.add(key)
        if abs(p1) <= tol and abs(p2) <= tol and len_i > 0:
            ux, uy = (x2 - x1) / len_i, (y2 - y1) / len_i
            b1 = (x3 - x1) * ux + (y3 - y1) * uy
            b2 = (x4 - x1) * ux + (y4 - y1) * uy
            overlap = min(len_i, max(b1, b2)) - max(0.0, min(b1, b2))
            if overlap > 0:
                shared_len[key] += overlap

    groups = []
    for i, f in enumerate(features):
        props = f["properties"]
        codes = props["soato_candidates"]
        groups.append({
            "index": i, "map_group": props["map_group"],
            "soato_candidates": codes,
            "names_en": [districts[c]["name_en"] for c in codes],
            "names_uz_lat": [districts[c]["name_uz_lat"] for c in codes],
            "region_codes": sorted({districts[c]["region_code"] for c in codes}),
            "boundary_status": props["status"],
            "boundary_source": props["source"],
        })
    queen = [set() for _ in features]
    rook = [set() for _ in features]
    edge_rows = []
    for a, b in sorted(touch):
        queen[a].add(b)
        queen[b].add(a)
        length_deg = shared_len.get((a, b), 0.0)
        is_rook = length_deg > 1e-7
        if is_rook:
            rook[a].add(b)
            rook[b].add(a)
        edge_rows.append({
            "a": groups[a]["map_group"], "b": groups[b]["map_group"],
            "queen": True, "rook": is_rook,
            "shared_boundary_degrees": length_deg,
            "shared_boundary_km_approx": length_deg * 111.32,
        })
    return groups, queen, rook, edge_rows


def moran_global_analytical(z, adj):
    """Global Moran's I, row-standardised W, Cliff-Ord randomisation variance.

    Isolates (degree 0) keep a zero row: they contribute to n and to the
    variance of z but have no lag. S0 is then n - n_isolates.
    """
    n = len(z)
    zbar = mean(z)
    dz = [v - zbar for v in z]
    m2 = sum(v * v for v in dz) / n
    if m2 == 0:
        return None
    w = [{j: 1.0 / len(adj[i]) for j in adj[i]} if adj[i] else {}
         for i in range(n)]
    s0 = sum(sum(row.values()) for row in w)
    num = sum(w[i][j] * dz[i] * dz[j] for i in range(n) for j in w[i])
    moran_i = (n / s0) * num / sum(v * v for v in dz)
    s1 = 0.5 * sum((w[i].get(j, 0.0) + w[j].get(i, 0.0)) ** 2
                   for i in range(n) for j in range(n) if j in w[i] or i in w[j])
    s2 = sum((sum(w[i].values()) +
              sum(w[j].get(i, 0.0) for j in range(n))) ** 2 for i in range(n))
    b2 = (sum(v ** 4 for v in dz) / n) / m2 ** 2
    expected = -1 / (n - 1)
    var = (n * ((n * n - 3 * n + 3) * s1 - n * s2 + 3 * s0 * s0)
           - b2 * ((n * n - n) * s1 - 2 * n * s2 + 6 * s0 * s0)) / \
          ((n - 1) * (n - 2) * (n - 3) * s0 * s0) - expected ** 2
    z_score = (moran_i - expected) / math.sqrt(var) if var > 0 else None
    # two-sided normal p
    p_norm = math.erfc(abs(z_score) / math.sqrt(2)) if z_score is not None else None
    return {"moran_i": moran_i, "expected_i": expected,
            "variance_randomisation": var, "z_randomisation": z_score,
            "p_normal_approx_two_sided": p_norm, "s0": s0, "n": n,
            "_dz": dz, "_m2": m2}


def moran_permutations(z, adj, seed, permutations=PERMUTATIONS):
    """Global + local Moran permutation inference in one pass.

    Global: values permuted over all locations. Local: conditional
    permutation - each location's own value is held fixed and neighbour
    values are drawn without replacement from the other locations
    (implemented by a swap correction on a single permutation per
    replicate, which is marginally exact for every location).
    Pseudo-p-values are two-sided: global centred on E[I] = -1/(n-1),
    local on |I_i|.
    """
    base = moran_global_analytical(z, adj)
    dz, m2, n = base["_dz"], base["_m2"], len(z)
    neighbours = [sorted(a) for a in adj]
    lags = [mean([dz[j] for j in neighbours[i]]) if neighbours[i] else 0.0
            for i in range(n)]
    local_i = [dz[i] * lags[i] / m2 if neighbours[i] else 0.0
               for i in range(n)]
    directed = [(i, j) for i in range(n) for j in neighbours[i]]
    s0 = base["s0"]
    denom = sum(v * v for v in dz)
    rng = random.Random(seed)
    idx = list(range(n))
    global_extreme = global_greater = 0
    local_extreme = [0] * n
    perm_global = []
    for _ in range(permutations):
        rng.shuffle(idx)
        pz = [dz[idx[i]] for i in range(n)]  # value at each location
        pos_of = [0] * n
        for loc, src in enumerate(idx):
            pos_of[src] = loc
        num = sum(pz[i] * pz[j] / len(neighbours[i]) for i, j in directed)
        i_perm = (n / s0) * num / denom
        perm_global.append(i_perm)
        if abs(i_perm - base["expected_i"]) >= \
                abs(base["moran_i"] - base["expected_i"]):
            global_extreme += 1
        if i_perm >= base["moran_i"]:
            global_greater += 1
        for i in range(n):
            if not neighbours[i]:
                continue
            # conditional: neighbours draw from values other than dz[i];
            # if dz[i] landed on a neighbour, swap in the value at i
            total = 0.0
            landed = pos_of[i]
            for j in neighbours[i]:
                total += pz[i] if j == landed else pz[j]
            lag_perm = total / len(neighbours[i])
            if abs(dz[i] * lag_perm / m2) >= abs(local_i[i]):
                local_extreme[i] += 1
    local_p = [(1 + c) / (1 + permutations) if neighbours[i] else None
               for i, c in enumerate(local_extreme)]
    quadrants = []
    for i in range(n):
        if not neighbours[i]:
            quadrants.append("isolate_no_neighbours")
        elif dz[i] >= 0 and lags[i] >= 0:
            quadrants.append("HH")
        elif dz[i] < 0 and lags[i] < 0:
            quadrants.append("LL")
        elif dz[i] >= 0:
            quadrants.append("HL")
        else:
            quadrants.append("LH")
    result = {k: v for k, v in base.items() if not k.startswith("_")}
    result.update({
        "permutations": permutations, "seed": seed,
        "pseudo_p_two_sided": (1 + global_extreme) / (1 + permutations),
        "pseudo_p_greater": (1 + global_greater) / (1 + permutations),
        "permutation_mean_i": mean(perm_global),
        "permutation_sd_i": math.sqrt(
            mean([(v - mean(perm_global)) ** 2 for v in perm_global])),
    })
    local = [{"local_moran_i": local_i[i], "spatial_lag_z": lags[i],
              "z_value": dz[i], "quadrant": quadrants[i],
              "pseudo_p_two_sided": local_p[i],
              "n_neighbours": len(neighbours[i])} for i in range(n)]
    return result, local


SPATIAL_VARIABLES = {
    # id: (label, transform, aggregation) aggregation over map-group districts
    "log_wage_2025": ("Log average monthly wage, 2025", "log", "employed_weighted_wage"),
    "log_retail_pc_2025": ("Log retail turnover per capita, 2025", "log", "pop_weighted:retail_pc"),
    "log_services_pc_2025": ("Log market services per capita, 2025", "log", "pop_weighted:services_pc"),
    "log_industry_pc_2025": ("Log industrial production per capita, 2025", "log", "total_pc:industry_output"),
    "log_investment_pc_2025": ("Log fixed-asset investment per capita, 2025", "log", "total_pc:investment_fixed_assets"),
    "unemployment_2025": ("Unemployment rate, 2025 (%)", "level", "pop_weighted:unemployment"),
    "enterprises_rate_2025": ("Enterprises per 1,000 population, 2025", "level", "pop_weighted:enterprises_rate"),
    "doctors_rate_2025": ("Doctors per 10,000 population, 2025", "level", "pop_weighted:doctors_rate"),
    "beds_rate_2025": ("Hospital beds per 10,000 population, 2025", "level", "pop_weighted:beds_rate"),
    "water_share_2025": ("Dwellings with drinking-water supply, 2025 (%)", "level", "pop_weighted:water_share"),
    "sewage_share_2025": ("Dwellings connected to sewage, 2025 (%)", "level", "env_pop_weighted:sewage_share"),
    "gas_share_2025": ("Dwellings supplied with natural gas, 2025 (%)", "level", "env_pop_weighted:gas_share"),
    "births_rate_2025": ("Births per 1,000 population, 2025", "level", "pop_weighted:births_rate"),
    "age65_share_2025": ("Residents aged 65+, 2025 (%)", "level", "pop_weighted:age65_share"),
    "children_3_13_share_2025": ("Children aged 3-13 share of population, 2025", "level", "child_share"),
    "composite_score": ("Composite development score (Phase 10.3, percentile-based)", "level", "composite"),
}


def group_value(panel, env, composite, codes, aggregation, year=2025):
    """Aggregate district values to a map group (Namangan combined)."""
    pops = {c: (panel.get((c, year)) or {}).get("population") for c in codes}
    if aggregation == "employed_weighted_wage":
        pts = [((panel.get((c, year)) or {}).get("wage"),
                (panel.get((c, year)) or {}).get("employed")) for c in codes]
        pts = [(v, w) for v, w in pts if v is not None and w]
        return sum(v * w for v, w in pts) / sum(w for _, w in pts) if pts else None
    if aggregation == "child_share":
        kids = pop = 0.0
        for c in codes:
            row = panel.get((c, year)) or {}
            if row.get("kids_3_5") is None or row.get("kids_7_13") is None \
                    or not row.get("population"):
                return None
            kids += row["kids_3_5"] + row["kids_7_13"]
            pop += row["population"]
        return kids / pop if pop else None
    if aggregation == "composite":
        pts = [(composite.get(c), pops[c]) for c in codes
               if composite.get(c) is not None and pops[c]]
        return sum(v * w for v, w in pts) / sum(w for _, w in pts) if pts else None
    kind, col = aggregation.split(":", 1)
    if kind == "total_pc":
        total = pop = 0.0
        for c in codes:
            v = (panel.get((c, year)) or {}).get(col)
            if v is None or not pops[c]:
                return None
            total += v
            pop += pops[c]
        return total * 1e6 / pop if pop else None  # thousand UZS per capita
    pts = []
    for c in codes:
        v = env.get((col, c, year)) if kind == "env_pop_weighted" else \
            (panel.get((c, year)) or {}).get(col)
        if v is not None and pops[c]:
            pts.append((v, pops[c]))
    if len(pts) < len(codes):
        return None
    return sum(v * w for v, w in pts) / sum(w for _, w in pts)


def spatial_analysis(panel, env, districts, crosswalk, composite):
    groups, queen, rook, edge_rows = build_weights(districts)
    n = len(groups)
    degrees = [len(a) for a in queen]
    weights_doc = {
        "metadata": {
            "description": "Queen and rook contiguity weights for Ochiq "
                           "Tuman map groups, derived from "
                           "data/boundary_source.geojson (candidate "
                           "boundaries, not official cadastral boundaries).",
            "n_groups": n,
            "queen_definition": "Boundaries touch at at least one point "
                                "(segment-level intersection incl. "
                                "T-junctions).",
            "rook_definition": "Shared boundary length > 0 (collinear "
                               "overlap of boundary segments).",
            "row_standardisation": "Moran calculations row-standardise: "
                                   "w_ij = 1 / degree(i). The isolate "
                                   "(Sokh exclave) has an all-zero row.",
            "namangan_combined": "Map group 1714401+1714212 combines "
                                 "Namangan city and Namangan district; "
                                 "values are aggregated, never split.",
            "generated_by": "scripts/build_advanced_analysis.py",
        },
        "summary": {
            "queen_edges": len(edge_rows),
            "rook_edges": sum(1 for e in edge_rows if e["rook"]),
            "queen_only_edges": sum(1 for e in edge_rows if not e["rook"]),
            "degree_min": min(degrees), "degree_median":
                quantile(sorted(degrees), 0.5), "degree_max": max(degrees),
            "degree_mean": mean(degrees),
            "isolates": [groups[i]["map_group"] for i in range(n)
                         if degrees[i] == 0],
        },
        "groups": [{**{k: g[k] for k in ("map_group", "soato_candidates",
                                         "names_en", "names_uz_lat",
                                         "region_codes", "boundary_status")},
                    "degree_queen": len(queen[g["index"]]),
                    "neighbours_queen": sorted(groups[j]["map_group"]
                                               for j in queen[g["index"]]),
                    "neighbours_rook": sorted(groups[j]["map_group"]
                                              for j in rook[g["index"]])}
                   for g in groups],
        "edges": edge_rows,
        "adjacency_queen": {groups[i]["map_group"]:
                            sorted(groups[j]["map_group"] for j in queen[i])
                            for i in range(n)},
        "adjacency_rook": {groups[i]["map_group"]:
                           sorted(groups[j]["map_group"] for j in rook[i])
                           for i in range(n)},
    }

    global_rows, local_by_var, rook_rows, isolate_rows = [], {}, [], []
    all_local_p, all_local_ref = [], []
    for vi, (var, (label, transform, aggregation)) in \
            enumerate(SPATIAL_VARIABLES.items()):
        values = []
        for g in groups:
            v = group_value(panel, env, composite, g["soato_candidates"],
                            aggregation)
            if v is not None and transform == "log":
                v = math.log(v) if v > 0 else None
            values.append(v)
        observed = [i for i, v in enumerate(values) if v is not None]
        missing = [groups[i]["map_group"] for i in range(n)
                   if values[i] is None]
        # induced subgraph on observed groups (missing never imputed)
        remap = {old: new for new, old in enumerate(observed)}
        adj = [{remap[j] for j in queen[i] if j in remap} for i in observed]
        z = [values[i] for i in observed]
        result, local = moran_permutations(z, adj, SEED + vi)
        global_rows.append({"variable": var, "label_en": label,
                            "transform": transform, "year": 2025,
                            "n_groups_observed": len(observed),
                            "missing_groups": missing, **result})
        rows = []
        for pos, i in enumerate(observed):
            row = {"map_group": groups[i]["map_group"],
                   "soato_candidates": groups[i]["soato_candidates"],
                   "names_en": groups[i]["names_en"],
                   "names_uz_lat": groups[i]["names_uz_lat"],
                   "value": values[i], **local[pos]}
            rows.append(row)
            all_local_p.append(row["pseudo_p_two_sided"])
            all_local_ref.append((var, len(rows) - 1))
        q_within = bh_fdr([r["pseudo_p_two_sided"] for r in rows])
        for r, q in zip(rows, q_within):
            r["q_bh_within_variable"] = q
            r["cluster_or_outlier_q05"] = (
                r["quadrant"] if (q is not None and q < 0.05) else None)
        local_by_var[var] = rows
        # rook sensitivity (analytical + permutation global only)
        adj_rook = [{remap[j] for j in rook[i] if j in remap}
                    for i in observed]
        rook_result, _ = moran_permutations(z, adj_rook, SEED + 1000 + vi,
                                            permutations=999)
        rook_rows.append({"variable": var, **rook_result})
        # isolate sensitivity: drop zero-degree groups
        keep = [pos for pos in range(len(observed)) if adj[pos]]
        remap2 = {old: new for new, old in enumerate(keep)}
        adj2 = [{remap2[j] for j in adj[pos] if j in remap2} for pos in keep]
        iso = moran_global_analytical([z[pos] for pos in keep], adj2)
        isolate_rows.append({"variable": var,
                             **{k: v for k, v in iso.items()
                                if not k.startswith("_")}})

    q_global = bh_fdr(all_local_p)
    for (var, pos), q in zip(all_local_ref, q_global):
        local_by_var[var][pos]["q_bh_across_all_variables"] = q

    cluster_summary = {}
    for var, rows in local_by_var.items():
        sig = [r for r in rows if r["cluster_or_outlier_q05"]]
        cluster_summary[var] = {
            "n_significant_q05_within_variable": len(sig),
            "by_quadrant": {q: sum(1 for r in sig if r["quadrant"] == q)
                            for q in ("HH", "LL", "HL", "LH")},
            "hh_groups": [r["names_en"] for r in sig if r["quadrant"] == "HH"],
            "ll_groups": [r["names_en"] for r in sig if r["quadrant"] == "LL"],
            "outlier_groups": [r["names_en"] for r in sig
                               if r["quadrant"] in ("HL", "LH")],
        }

    # spatial pattern of growth (no-break districts only, induced weights)
    growth_rows = []
    for var, ind, a, b in [("log_wage_growth_2017_2025", "wage", 2017, 2025),
                           ("log_retail_pc_growth_2010_2025", "retail_pc", 2010, 2025),
                           ("log_population_growth_2010_2026", "population", 2010, 2026)]:
        breaks = break_districts(crosswalk, a, b, "events")
        values = []
        for g in groups:
            if any(c in breaks for c in g["soato_candidates"]):
                values.append(None)
                continue
            # population-weighted growth of component districts
            pts = []
            for c in g["soato_candidates"]:
                v0 = value(panel, env, ind, c, a)
                v1 = value(panel, env, ind, c, b)
                pop = (panel.get((c, b)) or {}).get("population")
                if v0 and v1 and v0 > 0 and v1 > 0 and pop:
                    pts.append((math.log(v1 / v0) / (b - a), pop))
            values.append(sum(v * w for v, w in pts) / sum(w for _, w in pts)
                          if len(pts) == len(g["soato_candidates"]) else None)
        observed = [i for i, v in enumerate(values) if v is not None]
        remap = {old: new for new, old in enumerate(observed)}
        adj = [{remap[j] for j in queen[i] if j in remap} for i in observed]
        result, _ = moran_permutations([values[i] for i in observed], adj,
                                       SEED + 2000 + len(growth_rows))
        growth_rows.append({"variable": var, "indicator": ind,
                            "window": [a, b],
                            "n_groups_observed": len(observed),
                            "excluded_break_groups": n - len(observed),
                            **result})

    phase11 = {
        "weights_summary": weights_doc["summary"],
        "weights_file": "data/spatial_weights.json",
        "method": {
            "weights": "Queen contiguity, row-standardised; rook and "
                       "isolate-excluded sensitivities reported.",
            "permutations": PERMUTATIONS, "seed": SEED,
            "local_inference": "Conditional permutation pseudo-p "
                               "(two-sided on |I_i|); Benjamini-Hochberg "
                               "FDR within each variable (headline) and "
                               "across all variable-district tests "
                               "(sensitivity). HH/LL at q<0.05 are "
                               "clusters; HL/LH are spatial outliers.",
            "aggregation": "Map groups are the spatial units (205). "
                           "Namangan city+district values are aggregated "
                           "(population-weighted; wage "
                           "employment-weighted; industry/investment "
                           "totals summed per capita). Missing group "
                           "values are dropped with induced weights, "
                           "never imputed.",
            "caveats": ["Candidate boundaries, not official cadastral "
                        "boundaries; contiguity near digitising slivers "
                        "can differ from legal adjacency.",
                        "Moran's I measures spatial association, not "
                        "spillovers or causation; region-level policy and "
                        "geography both generate it.",
                        "Results depend on the weights choice (MAUP); "
                        "rook sensitivity bounds that dependence.",
                        "Sokh exclave has no Uzbek neighbour: it enters "
                        "global I with a zero row and has no local "
                        "statistic."],
        },
        "global_moran": global_rows,
        "local_moran": local_by_var,
        "cluster_summary": cluster_summary,
        "rook_sensitivity_global": rook_rows,
        "isolate_excluded_sensitivity_global": isolate_rows,
        "growth_global_moran": growth_rows,
    }
    return phase11, weights_doc


# --------------------------------------------------------------------------
# documentation (generated so numbers never drift from the JSON)
# --------------------------------------------------------------------------

def fmt(v, digits=3):
    if v is None:
        return "—"
    if isinstance(v, float) and abs(v) >= 10000:
        return f"{v:,.0f}"
    return f"{v:.{digits}f}"


def fmt_p(v):
    if v is None:
        return "—"
    return "<0.001" if v < 0.001 else f"{v:.3f}"


def build_docs(doc):
    p10, p11 = doc["phase10"], doc["phase11"]
    lines = []
    add = lines.append
    add("# Advanced analysis (Ochiq Tuman 2.0, Phases 10+11)")
    add("")
    add("Generated by `scripts/build_advanced_analysis.py` from the published "
        "district panel (`data/SIAT_panel.csv`), official environmental "
        "shares (`data/environment_official.csv`), the administrative "
        "crosswalk (`data/admin_crosswalk.json`), Phase 10.0 projections, "
        "the Phase 10.3 composite, and candidate boundaries "
        "(`data/boundary_source.geojson`). Full results: "
        "`data/advanced_analysis.json`; spatial weights: "
        "`data/spatial_weights.json`. Base site version 1.2.3; this module "
        "is not wired into the website.")
    add("")
    add("**District inequality is not household inequality.** Everything "
        "here compares district averages/totals. Missing values stay "
        "missing; nominal series enter only as within-year ratios or with "
        "year fixed effects; associations are not causal effects.")
    add("")
    add("## Phase 10 — convergence, inequality, specialisation, investment, demography")
    add("")
    add("### Inequality and sigma/beta convergence")
    add("")
    add("For each indicator and year: population-weighted and unweighted "
        "Gini and CV, population-weighted Theil T decomposed between vs "
        "within regions (identity verified), unweighted p90/p10 and "
        "top-decile share, nationally and for each of the 14 regions "
        "(`inequality_by_year` in the JSON). Sigma-convergence is the OLS "
        "slope of each dispersion measure on year (Newey–West lag-1 robust "
        "SE; balanced-panel Gini sensitivity alongside). Beta-convergence "
        "regresses annualised log growth on log initial level; the headline "
        "estimate excludes every district named in an administrative event "
        "(formation, merger, boundary transfer) inside the window, with "
        "include-all and narrower flagged-break sensitivities, plus a "
        "region-fixed-effects conditional estimate. All models report "
        "coefficients, classical and robust SEs, t, p, 95% CIs, n, R², F, "
        "and Breusch–Pagan / Jarque–Bera / leverage / Cook's D diagnostics.")
    add("")
    add("| Indicator | Window | Gini (w) first → last | Sigma slope/yr (NW p) | "
        "Beta slope excl. breaks (p) | n | Beta incl. all | Beta region-FE (p) |")
    add("|---|---|---|---|---|---|---|---|")
    sigma_by = {s["indicator"]: s for s in p10["sigma_convergence"]}
    beta_by = {b["indicator"]: b for b in p10["beta_convergence"]}
    for ind in INDICATORS:
        s, b = sigma_by.get(ind), beta_by.get(ind)
        if not s or not b:
            continue
        g = s["metrics"]["gini_population_weighted"]
        slope = g["ols_slope_on_year"]["terms"][1]
        full = b["windows"]["full"]
        head = full["headline_exclude_event_breaks"]
        incl = full["sensitivity_include_all"]
        cond = full.get("conditional_region_fe")
        add(f"| {ind} | {s['window'][0]}–{s['window'][1]} | "
            f"{fmt(g['first_value'])} → {fmt(g['last_value'])} | "
            f"{fmt(slope['estimate'], 4)} ({fmt_p(slope['robust_p'])}) | "
            f"{fmt(head['slope']['estimate'], 4)} ({fmt_p(head['slope']['p'])}) | "
            f"{head['n_districts']} | {fmt(incl['slope']['estimate'], 4)} | "
            f"{fmt(cond['slope']['estimate'], 4)} ({fmt_p(cond['slope']['p'])}) |"
            if cond else
            f"| {ind} | {s['window'][0]}–{s['window'][1]} | "
            f"{fmt(g['first_value'])} → {fmt(g['last_value'])} | "
            f"{fmt(slope['estimate'], 4)} ({fmt_p(slope['robust_p'])}) | "
            f"{fmt(head['slope']['estimate'], 4)} ({fmt_p(head['slope']['p'])}) | "
            f"{head['n_districts']} | {fmt(incl['slope']['estimate'], 4)} | — |")
    add("")
    add("Reading: a negative beta slope means initially-low districts grew "
        "faster (regression to the mean and measurement error produce the "
        "same sign, so beta without falling sigma is not convergence). "
        "Implied speeds and half-lives are in the JSON where defined. For "
        "bounded shares (water, sewage, gas) and unemployment, log-growth "
        "beta slopes partly reflect ceiling/floor mechanics.")
    add("")
    latest = {}
    for rec in p10["inequality_by_year"]:
        if rec["geography"] == "national":
            if rec["indicator"] not in latest or \
                    rec["year"] > latest[rec["indicator"]]["year"]:
                latest[rec["indicator"]] = rec
    add("Latest-year national inequality, ranked by population-weighted Gini:")
    add("")
    add("| Indicator | Year | n | Gini (w) | Gini (u) | CV (w) | Theil (w) | "
        "Between-region Theil % | p90/p10 |")
    add("|---|---|---|---|---|---|---|---|---|")
    for rec in sorted(latest.values(),
                      key=lambda r: -(r["gini_population_weighted"] or 0)):
        add(f"| {rec['indicator']} | {rec['year']} | {rec['n_districts']} | "
            f"{fmt(rec['gini_population_weighted'])} | "
            f"{fmt(rec['gini_unweighted'])} | {fmt(rec['cv_population_weighted'])} | "
            f"{fmt(rec['theil_population_weighted'])} | "
            f"{fmt(rec['theil_between_share_pct'], 1)} | {fmt(rec['p90_p10'], 2)} |")
    add("")
    add("### Location quotients")
    add("")
    lq = p10["location_quotients"]
    add("**No textbook employment location quotient is computed**: the panel "
        "has total employment but no sector employment by district, and "
        "district agriculture output is an all-zero placeholder (Phase 8.2). "
        "Inventing sector counts would violate the project's integrity "
        "rules. Two labelled substitutes use only additive published "
        "totals (2025):")
    add("")
    add("1. **Population-referenced concentration quotient** — district "
        "per-capita sector total relative to the national per-capita total "
        "(population-weighted mean exactly 1).")
    add("2. **Three-sector output-mix LQ + Krugman index** across industry, "
        "construction and market services (the only output sectors sharing "
        "a unit, billion UZS current prices, 2020+). Gross output "
        "double-counts intermediates and agriculture/retail are outside "
        "the mix, so this measures mix among measured sectors, not "
        "whole-economy specialisation.")
    add("")
    add("| Sector total | Districts with LQ > 1.25 | Districts with LQ < 0.75 | "
        "Highest LQ | Lowest LQ |")
    add("|---|---|---|---|---|")
    for col, s in lq["population_referenced_concentration_quotient"]["sectors"].items():
        top, bot = s["top5"][0], s["bottom5"][0]
        add(f"| {s['label_en']} | {s['n_lq_above_1_25']} | {s['n_lq_below_0_75']} | "
            f"{top['name_en']} ({fmt(top['lq'], 2)}) | "
            f"{bot['name_en']} ({fmt(bot['lq'], 2)}) |")
    mix = lq["three_sector_output_mix"]
    add("")
    add(f"National three-sector output shares (2025): " +
        ", ".join(f"{k} {fmt(100 * v, 1)}%"
                  for k, v in mix["national_shares"].items()) +
        f". Median Krugman specialisation {fmt(mix['krugman_change_2020_to_year']['median_2020'])} "
        f"in 2020 → {fmt(mix['krugman_change_2020_to_year']['median_year'])} in 2025 "
        f"({mix['krugman_change_2020_to_year']['n_districts_both_years']} districts both years). "
        "Most specialised districts and full district-level quotients are "
        "in the JSON.")
    add("")
    add("### Lagged investment associations")
    add("")
    add("Pooled district-year OLS of subsequent outcome growth on lagged "
        "log fixed-asset investment per capita; SEs clustered by district; "
        "break-spanning observations dropped. Spec A: year FE. Spec B: + "
        "baseline outcome, log population, unemployment, region and year "
        "FE. Spec C: district and year FE (within; Nickell-bias caveat). "
        "Investment is lumpy (single projects dominate small districts) and "
        "responds to expected growth, so these are descriptive "
        "associations, not returns to investment.")
    add("")
    add("| Outcome | Horizon | Spec | Coef. on log inv. pc (cluster p) | "
        "10% higher inv. pc → | n obs |")
    add("|---|---|---|---|---|---|")
    for r in p10["investment_associations"]:
        if r["spec"] == "C_district_year_fe" and r["horizon_years"] == 1:
            continue
        f = r["focal_coefficient"]
        unit = "log pts/yr" if "log" in r["outcome_transform"] else "pp/yr"
        add(f"| {r['outcome']} | {r['horizon_years']}y | {r['spec'][:1]} | "
            f"{fmt(f['estimate'], 4)} ({fmt_p(f['robust_p'])}) | "
            f"{fmt(r['effect_of_10pct_higher_investment_pc'], 4)} {unit} | "
            f"{r['n_obs']} |")
    add("")
    add("(Spec C at the 1-year horizon is in the JSON; the table keeps the "
        "3-year within estimate.) Full coefficients and diagnostics for "
        "every model are in the JSON.")
    add("")
    add("Reading: the associations are fragile. Wage growth is positively "
        "associated with lagged investment in specs A/B but not within "
        "districts (C); retail and industry flip sign between A and B "
        "(baseline-level controls absorb mean reversion); unemployment "
        "flips sign the other way; employment shows no association in any "
        "spec. Nothing here supports a causal return-to-investment claim.")
    add("")
    add("### Demographic pressure")
    add("")
    demo = p10["demographic_pressure"]
    nat = demo["national"]
    add(f"National (population-weighted): children 3–13 are "
        f"{fmt(100 * nat['children_3_13_share_2026'], 1)}% of the 2026 "
        f"population, residents 65+ {fmt(nat['age65_share_2026'], 1)}%, "
        f"births {fmt(nat['births_rate_2025'], 1)} per 1,000 (2025), "
        f"partial dependency proxy {fmt(nat['dependency_proxy_per_employed'])} "
        f"per employed person. The Phase 10.0 central projection adds "
        f"{nat['projected_additional_residents_2026_2035']:,.0f} residents "
        f"by 2035 ({fmt(nat['projected_growth_2026_2035_pct'], 1)}%; trend "
        f"projection, not observed, no age structure). "
        f"{nat['n_districts_with_3plus_pressure_flags']} districts sit in "
        "the top national quintile on at least three of four pressure "
        "variables (child share, dependency proxy, births rate, 2016–2026 "
        "population CAGR excluding break districts) — a transparent flag "
        "count, not a composite index. District and regional tables, "
        "percentile ranks, correlations and within-region service-level "
        "associations are in the JSON. Ages 0–2, 6 and 14–17 are not "
        "published at district level, so child/dependency measures are "
        "partial by construction.")
    add("")
    add("## Phase 11 — spatial autocorrelation")
    add("")
    ws = p11["weights_summary"]
    add(f"Queen contiguity over {ws['queen_edges']} edges among 205 map "
        f"groups (Namangan city+district combined, never split); "
        f"{ws['rook_edges']} rook edges, {ws['queen_only_edges']} "
        f"queen-only (point touches); degree median {fmt(ws['degree_median'], 0)}, "
        f"range {ws['degree_min']}–{ws['degree_max']}; isolate: "
        f"{', '.join(ws['isolates'])} (Sokh exclave — no Uzbek neighbour, "
        "zero row in W, no local statistic). Weights are downloadable in "
        "`data/spatial_weights.json` (adjacency, edges, shared-boundary "
        "lengths). Boundaries are candidate, not official cadastral.")
    add("")
    add(f"Global Moran's I (row-standardised W) with Cliff–Ord "
        f"randomisation z and {PERMUTATIONS} permutations (seed {SEED}); "
        "local Moran with conditional permutation and Benjamini–Hochberg "
        "FDR within each variable (q < 0.05: HH/LL = clusters, HL/LH = "
        "outliers; across-all-variables q also in the JSON). Rook-weights "
        "and isolate-excluded sensitivities are in the JSON. Moran's I is "
        "spatial association, not evidence of spillovers.")
    add("")
    add("| Variable | n groups | Moran's I | E[I] | z (randomisation) | "
        "Permutation p (two-sided) | Significant local (q<0.05) HH/LL/HL/LH |")
    add("|---|---|---|---|---|---|---|")
    for r in p11["global_moran"]:
        cs = p11["cluster_summary"][r["variable"]]["by_quadrant"]
        add(f"| {r['variable']} | {r['n_groups_observed']} | "
            f"{fmt(r['moran_i'])} | {fmt(r['expected_i'], 4)} | "
            f"{fmt(r['z_randomisation'], 2)} | {fmt(r['pseudo_p_two_sided'], 4)} | "
            f"{cs['HH']}/{cs['LL']}/{cs['HL']}/{cs['LH']} |")
    add("")
    add("Growth windows (break districts excluded, induced weights):")
    add("")
    add("| Variable | n groups | Moran's I | Permutation p |")
    add("|---|---|---|---|")
    for r in p11["growth_global_moran"]:
        add(f"| {r['variable']} | {r['n_groups_observed']} | "
            f"{fmt(r['moran_i'])} | {fmt(r['pseudo_p_two_sided'], 4)} |")
    add("")
    add("## Verification")
    add("")
    add("`python3 scripts/build_advanced_analysis.py --verify` rebuilds "
        "everything in memory and checks: Theil decomposition identity; "
        "Gini/CV bounds; OLS residual orthogonality on a worked model; "
        "concentration-quotient population-weighted mean = 1; adjacency "
        "symmetry, no self-loops, queen ⊇ rook; permutation reproducibility "
        "under the fixed seed; BH q-value monotonicity; no NaN/Infinity "
        "anywhere in the outputs; and byte-identity with the files on disk.")
    add("")
    add("## Limitations")
    add("")
    add("- Between-district disparities only; within-district inequality is "
        "invisible and typically larger.")
    add("- District GRP and sector employment do not exist in the published "
        "data; no district income convergence or employment LQ is claimed.")
    add("- Nominal convergence slopes absorb common inflation in the "
        "intercept/year FE only; regional price differences are uncontrolled.")
    add("- Administrative events are excluded by effect year; smaller "
        "boundary adjustments below the crosswalk's record would remain.")
    add("- Investment associations are not causal; demographic pressure "
        "measures omit unpublished age groups; projections are trend "
        "extrapolations without age structure.")
    add("- Spatial results inherit candidate-boundary error and the "
        "weights/MAUP choice; the Namangan combined group and Sokh isolate "
        "are handled as documented, never split or imputed.")
    add("")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# assembly + verification
# --------------------------------------------------------------------------

def build():
    panel, env, districts, regions, crosswalk, projections, composite = load_all()
    inequality_records, series = build_inequality(panel, env, districts, regions)
    phase10 = {
        "indicators": {ind: {"label_en": v[0], "unit": v[1], "nominal": v[2]}
                       for ind, v in INDICATORS.items()},
        "inequality_by_year": inequality_records,
        "sigma_convergence": sigma_convergence(
            panel, env, districts, crosswalk, series),
        "beta_convergence": beta_convergence(
            panel, env, districts, crosswalk, series),
        "location_quotients": location_quotients(panel, districts),
        "investment_associations": investment_associations(
            panel, env, districts, crosswalk),
        "demographic_pressure": demographic_pressure(
            panel, env, districts, regions, crosswalk, projections),
    }
    phase11, weights_doc = spatial_analysis(
        panel, env, districts, crosswalk, composite)
    doc = {
        "schema_version": 1,
        "phase": "Ochiq Tuman 2.0 Phase 10+11 advanced analysis",
        "base_site_version": "1.2.3",
        "generated_by": "scripts/build_advanced_analysis.py",
        "documentation": "docs/ADVANCED_ANALYSIS.md",
        "seed": SEED, "permutations": PERMUTATIONS,
        "sources": ["data/SIAT_panel.csv", "data/environment_official.csv",
                    "data/admin_crosswalk.json", "data/district_names.json",
                    "data/population_projections.csv", "data/composite.csv",
                    "data/boundary_source.geojson"],
        "guardrails": [
            "Missing values remain null, never zero-filled or imputed.",
            "Regional/national figures are never copied into districts.",
            "District inequality is not household inequality.",
            "Nominal series enter only as within-year ratios or with year "
            "fixed effects.",
            "Administrative-break districts are excluded from headline "
            "long-window estimates; including-breaks sensitivities are "
            "always reported.",
            "Associations (investment, demographic, spatial) are not "
            "causal effects.",
            "Namangan city+district map group is aggregated, never split; "
            "Sokh exclave isolate is kept with a zero weights row.",
        ],
        "phase10": phase10,
        "phase11": phase11,
    }
    return clean(doc), clean(weights_doc)


def verify(doc, weights_doc):
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "passed": bool(ok), "detail": detail})

    # Theil identity + inequality bounds
    worst = 0.0
    bounds_ok = True
    for rec in doc["phase10"]["inequality_by_year"]:
        if rec["geography"] == "national":
            ident = abs(rec["theil_between_regions"] +
                        rec["theil_within_regions"] -
                        rec["theil_population_weighted"])
            worst = max(worst, ident)
        for key in ("gini_population_weighted", "gini_unweighted"):
            if rec[key] is not None and not (-1e-9 <= rec[key] <= 1 + 1e-9):
                bounds_ok = False
        if rec["cv_population_weighted"] is not None and \
                rec["cv_population_weighted"] < 0:
            bounds_ok = False
    check("theil_between_plus_within_equals_total", worst < 2e-6,
          f"max |between+within-total| = {worst:.2e} (rounding tolerance)")
    check("gini_cv_bounds", bounds_ok)

    # OLS orthogonality on a worked model
    rng = random.Random(1)
    X = [[1.0, rng.uniform(-1, 1)] for _ in range(60)]
    y = [2 + 3 * row[1] + rng.gauss(0, 0.5) for row in X]
    model = ols(y, X, ["intercept", "x"])
    orth = max(abs(sum(X[i][a] * model["_resid"][i] for i in range(60)))
               for a in range(2))
    check("ols_residual_orthogonality", orth < 1e-8, f"max |X'e| = {orth:.2e}")
    check("ols_recovers_known_slope",
          abs(model["terms"][1]["estimate"] - 3) < 0.5,
          f"slope = {model['terms'][1]['estimate']:.3f} (true 3)")

    # concentration quotient weighted mean = 1 (recompute from district rows)
    lq = doc["phase10"]["location_quotients"]
    panel, env, districts, regions, crosswalk, projections, composite = load_all()
    worst_lq = 0.0
    for col in LQ_SECTORS:
        pts = []
        for row in lq["districts"]:
            pop = (panel.get((row["soato_code"], 2025)) or {}).get("population")
            if row[f"lq_{col}"] is not None and pop:
                pts.append((row[f"lq_{col}"], pop))
        wmean = sum(v * w for v, w in pts) / sum(w for _, w in pts)
        worst_lq = max(worst_lq, abs(wmean - 1))
    check("concentration_quotient_population_weighted_mean_is_1",
          worst_lq < 2e-6, f"max deviation = {worst_lq:.2e}")

    # adjacency properties
    adj_q = weights_doc["adjacency_queen"]
    adj_r = weights_doc["adjacency_rook"]
    sym = all(a in adj_q[b] for a, ns in adj_q.items() for b in ns)
    no_self = all(a not in ns for a, ns in adj_q.items())
    rook_subset = all(set(adj_r[a]) <= set(adj_q[a]) for a in adj_q)
    check("queen_adjacency_symmetric_no_self_loops", sym and no_self)
    check("rook_subset_of_queen", rook_subset)
    check("weights_cover_205_groups", len(adj_q) == 205, f"n = {len(adj_q)}")

    # permutation reproducibility + BH monotonicity
    z = [math.sin(i) for i in range(30)]
    adj = [{i - 1, i + 1} & set(range(30)) for i in range(30)]
    r1, _ = moran_permutations(z, adj, 42, permutations=199)
    r2, _ = moran_permutations(z, adj, 42, permutations=199)
    check("moran_permutation_reproducible_under_seed",
          r1["pseudo_p_two_sided"] == r2["pseudo_p_two_sided"] and
          r1["moran_i"] == r2["moran_i"])
    q = bh_fdr([0.001, 0.01, 0.04, 0.2, 0.9])
    check("bh_fdr_monotone_and_bounded",
          all(q[i] <= q[i + 1] for i in range(4)) and q[-1] <= 1)

    # no non-finite anywhere (clean() maps them to None; scan raw dumps)
    for name, obj in (("advanced_analysis", doc), ("spatial_weights", weights_doc)):
        text = json.dumps(obj, allow_nan=False)
        check(f"no_nan_or_infinity_in_{name}",
              "NaN" not in text and "Infinity" not in text)

    # local Moran rows cover observed groups; q-values in [0,1]
    ok = True
    for var, rows in doc["phase11"]["local_moran"].items():
        for r in rows:
            for key in ("q_bh_within_variable", "q_bh_across_all_variables"):
                if r[key] is not None and not (0 <= r[key] <= 1):
                    ok = False
    check("local_moran_q_values_in_unit_interval", ok)
    return checks


def main():
    verify_only = "--verify" in sys.argv
    doc, weights_doc = build()
    checks = verify(doc, weights_doc)
    doc["verification"] = {"checks": checks,
                           "all_passed": all(c["passed"] for c in checks)}
    docs_text = build_docs(doc)
    outputs = {
        DATA / "advanced_analysis.json":
            json.dumps(doc, ensure_ascii=False, indent=1) + "\n",
        DATA / "spatial_weights.json":
            json.dumps(weights_doc, ensure_ascii=False, indent=1) + "\n",
        DOCS / "ADVANCED_ANALYSIS.md": docs_text,
    }
    failed = [c for c in checks if not c["passed"]]
    for c in checks:
        print(f"{'PASS' if c['passed'] else 'FAIL'}  {c['name']}  {c['detail']}")
    if verify_only:
        for path, text in outputs.items():
            same = path.exists() and path.read_text(encoding="utf-8") == text
            print(f"{'PASS' if same else 'FAIL'}  on_disk_matches_rebuild  {path}")
            if not same:
                failed.append({"name": f"on_disk_matches_rebuild:{path}"})
    else:
        for path, text in outputs.items():
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path} ({len(text.encode('utf-8')):,} bytes)")
    if failed:
        print(f"{len(failed)} check(s) failed", file=sys.stderr)
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
