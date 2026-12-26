"""Ochiq Tuman 2.0 Phase 9: population forecast validation.

Rolling-origin (expanding-window) backtests of four transparent
trend methods on the SIAT district population panel
(data/SIAT_panel.csv, 2010-2026), at national level (sum of district
values present each year) and district level:

- naive:      last observed value, flat;
- growth:     mean annual log growth over the training window
              (administrative break-year intervals excluded);
- log-linear: OLS of log population on year, extrapolated;
- damped:     log-linear slope with geometric damping
              (phi = 0.85 fixed a priori; increments
              slope * phi^i in year i of the horizon).

Origins 2015-2025, horizons 1/3/5 years (target <= 2026), plus a
10-year horizon from origin 2016. Training window is expanding from
2010, except that a district with an administrative break
(data/admin_crosswalk.json) trains from its last break year.
Districts with a break inside the forecast window, fewer than 5
training observations, or missing origin/target values are excluded
from district scoring and counted - never imputed, never spliced.
All four methods are scored on the same eligible district set per
origin/horizon.

Metrics: MAE, RMSE, MAPE, median APE, bias (mean % error), and
80%/95% prediction-interval coverage and width. Intervals are
log-normal approximations: forecast log +/- z * sigma * sqrt(h),
sigma from in-sample one-step residuals of the same method. They
are labelled approximate - in-sample sigma and overlapping origins
mean coverage is a diagnostic, not a calibrated guarantee.

Outputs: data/forecast_validation.json, docs/FORECAST_VALIDATION.md.
Stdlib only. Run from repository root:
    python3 scripts/build_forecast_validation.py
"""
import csv
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHI = 0.85
PHI_SENSITIVITY = [0.70, 0.95]
MIN_TRAIN = 5
ORIGINS = list(range(2015, 2026))
HORIZONS = [1, 3, 5]
LONG_HORIZON = (2016, 10)  # origin, horizon
Z = {80: 1.2816, 95: 1.9600}
METHODS = ["naive", "growth", "log_linear", "damped"]


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def quantile(sorted_xs, q):
    if not sorted_xs:
        return None
    if len(sorted_xs) == 1:
        return sorted_xs[0]
    pos = q * (len(sorted_xs) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_xs) - 1)
    return sorted_xs[lo] + (pos - lo) * (sorted_xs[hi] - sorted_xs[lo])


def ols_log_linear(years, logs):
    """Return (intercept_at_year0, slope, residual_sd)."""
    n = len(years)
    mx, my = mean(years), mean(logs)
    sxx = sum((x - mx) ** 2 for x in years)
    slope = sum((x - mx) * (y - my) for x, y in zip(years, logs)) / sxx
    intercept = my - slope * mx
    resid = [y - (intercept + slope * x) for x, y in zip(years, logs)]
    sd = math.sqrt(sum(r * r for r in resid) / max(1, n - 2))
    return intercept, slope, sd


def forecast(series, origin, horizon, breaks=(), phi=PHI):
    """Forecasts {method: (point, sigma_log)} or None if ineligible.

    series: {year: population}. Training years are <= origin, from
    2010 or the last administrative break year if later. Break-year
    log differences are excluded from growth estimation.
    """
    if origin not in series:
        return None
    start = 2010
    past_breaks = [b for b in breaks if b <= origin]
    if past_breaks:
        start = max(start, max(past_breaks))
    years = [y for y in range(start, origin + 1) if y in series]
    if len(years) < MIN_TRAIN or years[-1] != origin:
        return None
    logs = [math.log(series[y]) for y in years]
    last = series[origin]
    diffs = [math.log(series[y] / series[y - 1])
             for y in years[1:]
             if y - 1 in series and y not in breaks]
    if len(diffs) < MIN_TRAIN - 1:
        return None
    g = mean(diffs)
    sd_diff = statistics.pstdev(diffs) if len(diffs) > 1 else 0.0
    sd_growth = (statistics.pstdev([d - g for d in diffs])
                 if len(diffs) > 1 else 0.0)
    intercept, slope, sd_resid = ols_log_linear(years, logs)
    target = origin + horizon
    damped_increment = slope * sum(phi ** i
                                   for i in range(1, horizon + 1))
    return {
        "naive": (last, sd_diff),
        "growth": (last * math.exp(g * horizon), sd_growth),
        "log_linear": (math.exp(intercept + slope * target), sd_resid),
        "damped": (last * math.exp(damped_increment), sd_resid),
        "_train": {"start": start, "n_years": len(years),
                   "growth_pct": round(g * 100, 3),
                   "log_linear_slope_pct": round(slope * 100, 3)},
    }


def metrics(records):
    """records: [(forecast, actual, sigma_log, horizon)]."""
    if not records:
        return None
    errors = [f - a for f, a, _, _ in records]
    pct = [(f - a) / a * 100 for f, a, _, _ in records]
    ape = sorted(abs(p) for p in pct)
    out = {
        "n": len(records),
        "mae_persons": round(mean([abs(e) for e in errors])),
        "median_abs_error_persons": round(quantile(
            sorted(abs(e) for e in errors), 0.5)),
        "rmse_persons": round(math.sqrt(mean([e * e for e in errors]))),
        "mape_pct": round(mean(ape), 3),
        "median_ape_pct": round(quantile(ape, 0.5), 3),
        "p90_ape_pct": round(quantile(ape, 0.9), 3),
        "bias_pct": round(mean(pct), 3),
        "bias_persons": round(mean(errors)),
    }
    for level, z in Z.items():
        covered, widths = [], []
        for f, a, sigma, h in records:
            half = z * sigma * math.sqrt(h)
            lo, hi = f * math.exp(-half), f * math.exp(half)
            covered.append(1 if lo <= a <= hi else 0)
            widths.append((hi - lo) / a * 100)
        out[f"coverage{level}_pct"] = round(mean(covered) * 100, 1)
        out[f"mean_interval{level}_width_pct_of_actual"] = \
            round(mean(widths), 2)
    return out


def main():
    pop, names = {}, {}
    with open(ROOT / "data/SIAT_panel.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            names[r["soato_code"]] = r["district_name_uz_lat"]
            if r["population"]:
                pop.setdefault(r["soato_code"], {})[int(r["year"])] = \
                    float(r["population"])
    codes = sorted(pop)
    crosswalk = json.loads(
        (ROOT / "data/admin_crosswalk.json").read_text("utf-8"))
    breaks = {c: set(v) for c, v in crosswalk["breaks_by_soato"].items()}

    years_all = list(range(2010, 2027))
    national = {y: sum(pop[c][y] for c in codes if y in pop[c])
                for y in years_all}
    national_n = {y: sum(1 for c in codes if y in pop[c])
                  for y in years_all}

    origin_horizons = [(o, h) for o in ORIGINS for h in HORIZONS
                       if o + h <= 2026] + [LONG_HORIZON]

    # records[level][method][horizon] = [(f, a, sigma, h, origin, code)]
    records = {lvl: {m: {} for m in METHODS}
               for lvl in ("national", "district")}
    by_origin = []
    exclusions = {}
    district_records = {c: {m: {} for m in METHODS} for c in codes}

    for origin, horizon in origin_horizons:
        target = origin + horizon
        entry = {"origin": origin, "horizon": horizon, "target": target}

        # national (territory constant; breaks do not apply to total)
        fc = forecast(national, origin, horizon)
        entry["national"] = {}
        for m in METHODS:
            point, sigma = fc[m]
            records["national"][m].setdefault(horizon, []).append(
                (point, national[target], sigma, horizon))
            entry["national"][m] = {
                "forecast": round(point), "actual": round(national[target]),
                "error_pct": round((point - national[target])
                                   / national[target] * 100, 3)}
        entry["national"]["train"] = fc["_train"]

        # districts, common eligible set across methods
        eligible, excluded = [], {"break_in_forecast_window": 0,
                                  "missing_origin_or_target": 0,
                                  "insufficient_training": 0}
        forecasts = {}
        for c in codes:
            if origin not in pop[c] or target not in pop[c]:
                excluded["missing_origin_or_target"] += 1
                continue
            if any(origin < b <= target for b in breaks.get(c, ())):
                excluded["break_in_forecast_window"] += 1
                continue
            fc = forecast(pop[c], origin, horizon, breaks.get(c, ()))
            if fc is None:
                excluded["insufficient_training"] += 1
                continue
            eligible.append(c)
            forecasts[c] = fc
        entry["district"] = {"n_eligible": len(eligible),
                             "excluded": excluded, "methods": {}}
        exclusions[f"{origin}+{horizon}"] = excluded
        for m in METHODS:
            recs = []
            for c in eligible:
                point, sigma = forecasts[c][m]
                rec = (point, pop[c][target], sigma, horizon)
                recs.append(rec)
                records["district"][m].setdefault(horizon, []).append(rec)
                district_records[c][m].setdefault(horizon, []).append(rec)
            entry["district"]["methods"][m] = metrics(recs)
        by_origin.append(entry)

    def summarise(level):
        out = {}
        for m in METHODS:
            out[m] = {}
            for h in sorted(records[level][m]):
                out[m][str(h)] = metrics(records[level][m][h])
            pooled = [r for h in records[level][m]
                      for r in records[level][m][h] if h in HORIZONS]
            out[m]["pooled_1_3_5"] = metrics(pooled)
        return out

    summary = {lvl: summarise(lvl) for lvl in records}

    # population-weighted district MAPE (large districts count more)
    weighted = {}
    for m in METHODS:
        weighted[m] = {}
        for h in HORIZONS + [LONG_HORIZON[1]]:
            recs = records["district"][m].get(h, [])
            if recs:
                weighted[m][str(h)] = round(
                    sum(abs(f - a) for f, a, _, _ in recs)
                    / sum(a for _, a, _, _ in recs) * 100, 3)

    # damped-phi sensitivity (district + national, pooled 1/3/5)
    phi_sensitivity = {}
    for phi in PHI_SENSITIVITY + [PHI]:
        recs_d, recs_n = [], []
        for origin, horizon in origin_horizons:
            if horizon not in HORIZONS:
                continue
            target = origin + horizon
            fc = forecast(national, origin, horizon, phi=phi)
            recs_n.append((fc["damped"][0], national[target],
                           fc["damped"][1], horizon))
            for c in codes:
                if origin not in pop[c] or target not in pop[c]:
                    continue
                if any(origin < b <= target for b in breaks.get(c, ())):
                    continue
                fc = forecast(pop[c], origin, horizon,
                              breaks.get(c, ()), phi=phi)
                if fc is None:
                    continue
                recs_d.append((fc["damped"][0], pop[c][target],
                               fc["damped"][1], horizon))
        phi_sensitivity[str(phi)] = {
            "district_pooled_1_3_5": metrics(recs_d),
            "national_pooled_1_3_5": metrics(recs_n),
        }

    # per-district accuracy summary
    districts = {}
    for c in codes:
        entry = {"name": names[c],
                 "series_years": [min(pop[c]), max(pop[c])],
                 "n_years": len(pop[c]),
                 "admin_breaks": sorted(breaks.get(c, ())),
                 "methods": {}}
        for m in METHODS:
            entry["methods"][m] = {}
            for h in sorted(district_records[c][m]):
                recs = district_records[c][m][h]
                entry["methods"][m][str(h)] = {
                    "n_origins": len(recs),
                    "mape_pct": round(mean(
                        [abs(f - a) / a * 100 for f, a, _, _ in recs]), 3),
                    "bias_pct": round(mean(
                        [(f - a) / a * 100 for f, a, _, _ in recs]), 3),
                }
        districts[c] = entry

    # worst district forecasts at horizon 5, growth method, for context
    worst = []
    for origin, horizon in origin_horizons:
        if horizon != 5:
            continue
        target = origin + horizon
        for c in codes:
            if origin not in pop[c] or target not in pop[c]:
                continue
            if any(origin < b <= target for b in breaks.get(c, ())):
                continue
            fc = forecast(pop[c], origin, horizon, breaks.get(c, ()))
            if fc is None:
                continue
            err = (fc["growth"][0] - pop[c][target]) / pop[c][target] * 100
            worst.append({"soato_code": c, "name": names[c],
                          "origin": origin, "target": target,
                          "error_pct": round(err, 2)})
    worst.sort(key=lambda w: -abs(w["error_pct"]))

    result = {
        "phase": "2.0 Phase 9",
        "generated_by": "scripts/build_forecast_validation.py",
        "inputs": ["data/SIAT_panel.csv", "data/admin_crosswalk.json"],
        "design": {
            "origins": ORIGINS,
            "horizons_years": HORIZONS,
            "long_horizon": {"origin": LONG_HORIZON[0],
                             "horizon": LONG_HORIZON[1]},
            "training_window": "expanding from 2010; districts with an "
                               "administrative break train from the "
                               "last break year; break-year log "
                               "differences excluded from growth",
            "min_training_years": MIN_TRAIN,
            "district_exclusions": "break inside forecast window, "
                                   "missing origin/target, or <5 "
                                   "training years; counted per "
                                   "origin/horizon, never imputed; "
                                   "common eligible set across methods",
            "methods": {
                "naive": "last observed value, flat",
                "growth": "last value x exp(mean annual log growth "
                          "over training window x horizon)",
                "log_linear": "OLS log population on year, "
                              "extrapolated",
                "damped": f"last value x exp(slope x sum phi^i, "
                          f"i=1..horizon), slope from log-linear OLS, "
                          f"phi={PHI} fixed a priori",
            },
            "intervals": "log forecast +/- z*sigma*sqrt(horizon), "
                         "sigma = in-sample one-step residual sd of "
                         "the same method; approximate, not "
                         "calibrated (in-sample sigma, overlapping "
                         "origins)",
            "national_series": "sum of district panel values present "
                               "each year (193 districts in 2010, 206 "
                               "from 2023 as districts split; "
                               "predecessor units cover the territory "
                               "before splits). Not an independently "
                               "published national series.",
        },
        "national_series": {str(y): {"population": round(national[y]),
                                     "districts_present": national_n[y]}
                            for y in years_all},
        "summary": summary,
        "district_population_weighted_mape_pct": weighted,
        "damped_phi_sensitivity": phi_sensitivity,
        "by_origin": by_origin,
        "exclusions_by_origin_horizon": exclusions,
        "worst_district_growth_errors_horizon5": worst[:10],
        "districts": districts,
        "caveats": [
            "The panel is administrative/register-based population "
            "estimates as published via SIAT, not census counts. "
            "Backtest 'actuals' are later vintages of the same "
            "administrative series, so this validates trend "
            "extrapolation against the register, not against a "
            "census benchmark. The preliminary 2026 census total "
            "(over 39 million, IMRS Atlas p.53; docs/IMRS_CONTEXT.md) "
            "is a different measurement and is not used as a target "
            "here; a census revision would shift levels and could "
            "change measured errors.",
            "Administrative boundary changes are handled by "
            "exclusion/retraining, never by splicing; districts "
            "formed recently have short or no backtest history, so "
            "district results describe established districts best.",
            "Overlapping rolling origins share training and target "
            "years: pooled metrics average correlated errors and "
            "are not independent samples; no significance tests are "
            "claimed.",
            "Trend methods cannot anticipate fertility, mortality "
            "or migration regime change, policy shocks, or future "
            "boundary changes. The published projections "
            "(docs/PROJECTIONS.md) use a shrinkage estimator, not "
            "any of these four methods; this validation benchmarks "
            "simple alternatives, it does not re-validate that "
            "estimator (its own backtests are in "
            "data/population_projections.json).",
            "Interval coverage uses in-sample residual sigma and a "
            "sqrt(horizon) scaling; under-coverage at longer "
            "horizons is expected if growth drifts.",
        ],
    }
    (ROOT / "data/forecast_validation.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

    # --- documentation ---------------------------------------------------
    def table(level):
        rows = []
        for m in METHODS:
            cells = []
            for h in ["1", "3", "5", "10"]:
                v = summary[level][m].get(h)
                cells.append("—" if v is None else
                             f"{v['mape_pct']:.2f} ({v['bias_pct']:+.2f})")
            rows.append(f"| {m} | " + " | ".join(cells) + " |")
        return "\n".join(rows)

    def coverage_table(level):
        rows = []
        for m in METHODS:
            cells = []
            for h in ["1", "3", "5", "10"]:
                v = summary[level][m].get(h)
                cells.append("—" if v is None else
                             f"{v['coverage80_pct']:.0f} / "
                             f"{v['coverage95_pct']:.0f}")
            rows.append(f"| {m} | " + " | ".join(cells) + " |")
        return "\n".join(rows)

    nd = {h: summary["district"]["growth"][h]["n"] for h in ["1", "3", "5", "10"]}
    nn = {h: summary["national"]["growth"][h]["n"] for h in ["1", "3", "5", "10"]}
    worst_rows = "\n".join(
        f"| {w['name']} | {w['origin']}→{w['target']} | {w['error_pct']:+.1f}% |"
        for w in worst[:5])
    phi_rows = "\n".join(
        f"| {phi} | {v['district_pooled_1_3_5']['mape_pct']:.2f} "
        f"| {v['national_pooled_1_3_5']['mape_pct']:.2f} |"
        for phi, v in sorted(phi_sensitivity.items()))

    doc = f"""# Population forecast validation (Ochiq Tuman 2.0, Phase 9)

Rolling-origin backtests of four transparent trend methods on the
SIAT district population panel (2010–2026), national and district
level. Reproduce with `python3 scripts/build_forecast_validation.py`;
full numbers (MAE/RMSE/MAPE/median APE/bias, interval coverage and
width, per-origin and per-district detail) in
`data/forecast_validation.json`.

## Design

- **Origins** 2015–2025, **horizons** 1/3/5 years (target ≤ 2026),
  plus 10 years from origin 2016. Expanding training window from
  2010; a district with an administrative break
  (`data/admin_crosswalk.json`) trains from its last break year and
  break-year growth intervals are excluded.
- **Methods:** naive (flat), growth (mean annual log growth),
  log-linear (OLS of log population on year), damped (log-linear
  slope, increments damped by φ = {PHI} per year, fixed a priori).
- **District eligibility:** observed at origin and target, ≥{MIN_TRAIN}
  training years, no break inside the forecast window. Exclusions
  are counted per origin/horizon in the JSON and never imputed;
  all methods are scored on the same eligible set
  (district n: 1y {nd['1']}, 3y {nd['3']}, 5y {nd['5']}, 10y {nd['10']}
  district-origin pairs; national n: {nn['1']}/{nn['3']}/{nn['5']}/{nn['10']}).
- **National series:** sum of district values present each year
  (193 districts in 2010 → 206 from 2023 as districts split;
  predecessor units cover the territory). It is not an independently
  published national series.
- **Intervals:** log forecast ± z·σ·√horizon, σ from in-sample
  one-step residuals of the same method. Approximate by
  construction (in-sample σ, overlapping origins).

## Results: MAPE % (bias % in brackets)

District level (pooled over origins):

| Method | 1 year | 3 years | 5 years | 10 years |
|---|---|---|---|---|
{table('district')}

National level:

| Method | 1 year | 3 years | 5 years | 10 years |
|---|---|---|---|---|
{table('national')}

Population-weighted district MAPE (growth method):
{weighted['growth']['1']:.2f}% (1y), {weighted['growth']['3']:.2f}% (3y),
{weighted['growth']['5']:.2f}% (5y) — large districts are not
systematically easier or harder than the unweighted average unless
these differ materially from the table above.

Interval coverage, % of actuals inside 80% / 95% intervals,
district level:

| Method | 1 year | 3 years | 5 years | 10 years |
|---|---|---|---|---|
{coverage_table('district')}

National level:

| Method | 1 year | 3 years | 5 years | 10 years |
|---|---|---|---|---|
{coverage_table('national')}

Damped-φ sensitivity (pooled 1/3/5-year MAPE %):

| φ | District | National |
|---|---|---|
{phi_rows}

Largest district growth-method errors at horizon 5 (all origins):

| District | Origin→target | Error |
|---|---|---|
{worst_rows}

## Caveats

- **Register, not census.** The panel is administrative/
  register-based population estimates published via SIAT, not
  census counts. Backtest "actuals" are later vintages of the same
  administrative series, so this validates trend extrapolation
  against the register, not against a census benchmark. The
  preliminary 2026 census total (over 39 million, IMRS Atlas p. 53;
  `docs/IMRS_CONTEXT.md`) is a different measurement, is not used
  as a target here, and a census-based revision would shift levels
  and could change measured errors. District census results, when
  published, should trigger a re-validation against census levels
  before any projection is re-based.
- **Boundaries.** Administrative changes are handled by exclusion
  and retraining, never splicing. Recently formed districts have
  short or no backtest history, so district results describe
  established districts best; the excluded counts are in the JSON.
- **Correlated errors.** Overlapping rolling origins share training
  and target years; pooled metrics average correlated errors, not
  independent samples. No significance tests are claimed, and
  small MAPE differences between methods should not be over-read.
- **What trend methods cannot do.** None of the four anticipates
  fertility/mortality/migration regime change, policy shocks or
  future boundary changes. Negative bias at longer horizons (see
  tables) is the signature of growth accelerating relative to the
  training window — or of register coverage improving — and is a
  reason the published projections shrink district growth toward
  regional/national rates rather than extrapolating it raw.
- **Relation to published projections.** `docs/PROJECTIONS.md`
  uses a shrinkage estimator, not any method validated here; its
  own backtests are in `data/population_projections.json`
  (e.g. 2021→2026 MAPE 1.67%). This phase benchmarks the simple
  alternatives that estimator must beat, on a wider origin set.
- **Intervals** use in-sample σ and √horizon scaling; coverage
  below nominal at longer horizons means growth drift dominates
  year-to-year noise, and published bands should be read as
  scenarios, not confidence intervals.
"""
    (ROOT / "docs/FORECAST_VALIDATION.md").write_text(doc, encoding="utf-8")
    for lvl in ("district", "national"):
        print(lvl, {m: {h: summary[lvl][m][h]["mape_pct"]
                        for h in ("1", "3", "5", "10")}
                    for m in METHODS})


if __name__ == "__main__":
    main()
