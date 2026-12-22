#!/usr/bin/env python3
"""Phase 7.2: district satellite environmental indicators.

Inputs (from Sobirbe/ochiq-mahalla, not vendored here):
  research/stage12/research_display_wide.csv.gz  mahalla satellite layers + GHSL weights
  research/stage12/mahalla_meta.csv              mahalla area_km2
  research/stage12/indicator_registry.csv        provenance/eligibility rules

Method: mahalla values aggregated to district (dist_code). Land-type
indicators are area-weighted; summer land-surface temperature is
population-weighted (GHSL 2025 modelled weights, exposure interpretation)
and published only where eligible mahallas cover >=50% of district modelled
population — otherwise missing, never estimated. Built-up share is
sum(GHSL built surface)/sum(mahalla area). All values are satellite-derived
or modelled estimates, not official statistics and not station readings.
Namangan city + Namangan district share one mahalla group
(1714401+1714212), published combined, never split or duplicated.
"""
import csv, gzip, json, math, sys
from collections import defaultdict
from pathlib import Path

# id: (column, unit, period, weighting, scale, source note)
INDICATORS = {
    "vegetation_fraction_sentinel": ("sentinel_vegetation_fraction", "%", "summer 2025",
        "area", 100, "Sentinel-2 vegetation fraction via Ochiq Mahalla stage 11.2b3 (20/100 m sampling); includes crops"),
    "vegetation_change": ("vegetation_change", "percentage points", "2019–20 vs 2024–26",
        "area", 1, "Sentinel-2 vegetation fraction change via Ochiq Mahalla stage 11.2b4; includes crops"),
    "summer_lst_population_weighted": ("landsat_summer_lst", "°C", "summer 2025",
        "population", 1, "Landsat summer land-surface temperature (mean of pixel temporal medians) via Ochiq Mahalla stage 11.2b3; surface, not air, temperature"),
    "built_up_share_ghsl": ("ghsl_built_surface_2025", "%", "2025",
        "built_share", 100, "GHSL GHS-BUILT-S 2025 built surface via Ochiq Mahalla stage 10.8d; modelled estimate"),
    "climatic_water_deficit": ("climatic_water_deficit_baseline", "mm/year", "1991–2020 baseline",
        "area", 1, "TerraClimate climatic water deficit via Ochiq Mahalla stage 10.7; modelled water balance, not irrigation/drinking-water availability"),
}
LST_MIN_POP_COVERAGE = 0.5


def num(r, col):
    try:
        v = float(r[col])
    except (ValueError, TypeError):
        return None
    return v if math.isfinite(v) else None


def main(wide_path, meta_path, out_csv, out_json):
    wide = list(csv.DictReader(gzip.open(wide_path, "rt")))
    area = {r["mahalla_id"]: float(r["area_km2"]) for r in csv.DictReader(open(meta_path))}
    assert {r["mahalla_id"] for r in wide} == set(area), "mahalla id sets differ"
    groups = defaultdict(list)
    for r in wide:
        groups[r["dist_code"]].append(r)

    rows, series = [], {}
    for iid, (col, unit, period, weighting, scale, _src) in INDICATORS.items():
        series[iid] = {}
        for code in sorted(groups):
            ms = groups[code]
            elig = [r for r in ms if r[col + "__status"] == "eligible" and num(r, col) is not None]
            if weighting == "population":
                elig = [r for r in elig if r["ghsl_population_2025__status"] == "eligible"
                        and (num(r, "ghsl_population_2025") or 0) > 0]
                total_w = sum(num(r, "ghsl_population_2025") or 0 for r in ms
                              if r["ghsl_population_2025__status"] == "eligible")
                w = {r["mahalla_id"]: num(r, "ghsl_population_2025") for r in elig}
            else:
                total_w = sum(area[r["mahalla_id"]] for r in ms)
                w = {r["mahalla_id"]: area[r["mahalla_id"]] for r in elig}
            wsum = sum(w.values())
            coverage = wsum / total_w if total_w else 0
            value = sd = None
            if elig and wsum > 0 and not (weighting == "population" and coverage < LST_MIN_POP_COVERAGE):
                if weighting == "built_share":
                    # Denominator is eligible mahalla area only; coverage_share
                    # reports the excluded share, never treated as unbuilt.
                    value = scale * sum(num(r, col) for r in elig) / (wsum * 1e6)
                    xs = [(w[r["mahalla_id"]], 100 * num(r, col) / (area[r["mahalla_id"]] * 1e6)) for r in elig]
                else:
                    xs = [(w[r["mahalla_id"]], scale * num(r, col)) for r in elig]
                    value = sum(wi * x for wi, x in xs) / wsum
                sd = math.sqrt(sum(wi * (x - value) ** 2 for wi, x in xs) / wsum)
            vals = [scale * num(r, col) if weighting != "built_share"
                    else 100 * num(r, col) / (area[r["mahalla_id"]] * 1e6) for r in elig]
            rows.append({
                "indicator_id": iid, "district_code": code, "period": period, "unit": unit,
                "value": "" if value is None else round(value, 2),
                "within_district_sd": "" if sd is None else round(sd, 2),
                "mahalla_min": "" if not vals else round(min(vals), 2),
                "mahalla_max": "" if not vals else round(max(vals), 2),
                "mahallas": len(ms), "mahallas_eligible": len(elig),
                "coverage_share": round(coverage, 4), "weighting": weighting,
                "spatial_support": "district_aggregated_grid", "quality_flag": "modelled",
            })
            if value is not None:
                series[iid][code] = round(value, 2)

    with open(out_csv, "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows[0])); wtr.writeheader(); wtr.writerows(rows)
    meta = {
        "phase": "7.2 satellite environmental indicators",
        "method": ("Mahalla satellite layers from Sobirbe/ochiq-mahalla research/stage12 aggregated to "
                   "district: area-weighted for land-type indicators, GHSL-2025-population-weighted for "
                   "summer land-surface temperature (published only at >=50% population coverage), "
                   "built-up share as summed GHSL built surface over summed mahalla area. "
                   "204 districts + 1 combined group (1714401+1714212 Namangan city + Namangan district). "
                   "Satellite-derived/modelled estimates, not official statistics."),
        "licence": ("Ochiq Mahalla data CC BY 4.0; underlying Copernicus Sentinel-2, USGS Landsat, "
                    "EU JRC GHSL and TerraClimate under provider terms (see ochiq-mahalla DATA_LICENSE.md)."),
        "indicators": {iid: {"unit": u, "period": p, "weighting": wt, "source": s,
                             "districts": series[iid]}
                       for iid, (_c, u, p, wt, _s2, s) in INDICATORS.items()},
    }
    Path(out_json).write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    for iid in INDICATORS:
        print(iid, len(series[iid]), "district groups published")
    print(f"{len(rows)} rows, mahallas {len(wide)}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
