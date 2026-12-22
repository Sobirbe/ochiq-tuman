#!/usr/bin/env python3
"""Phase 7.0: district population-weighted PM2.5 exposure, 2015-2024.

Inputs (from Sobirbe/ochiq-mahalla, not vendored here):
  research/air_quality/mahalla_pm25.csv        ACAG V6.GL.03 annual means by mahalla
  research/stage12/research_display_wide.csv.gz dist_code + ghsl_population_2025 weights

Method: for each district and year, exposure = sum(pop_i * pm25_i) / sum(pop_i)
over mahallas with a GHSL 2025 population weight. Weights are fixed (2025) for
all years and are a modelled estimate, not an official count. Mahallas without
a weight are excluded and counted in population_coverage. Namangan city +
Namangan district share one mahalla group (1714401+1714212) and are published
as a combined group, never split or duplicated.
"""
import csv, gzip, json, math, sys
from collections import defaultdict
from pathlib import Path

YEARS = list(range(2015, 2025))

def main(pm25_path, wide_path, out_csv, out_json):
    pm = {r["mahalla_id"]: r for r in csv.DictReader(open(pm25_path))}
    wide = list(csv.DictReader(gzip.open(wide_path, "rt")))
    assert {r["mahalla_id"] for r in wide} == set(pm), "mahalla id sets differ"
    groups = defaultdict(list)
    for r in wide:
        groups[r["dist_code"]].append(r)
    rows, series = [], {}
    for code in sorted(groups):
        ms = groups[code]
        weighted = [r for r in ms if r["ghsl_population_2025"] not in ("", "nan", "None")
                    and float(r["ghsl_population_2025"]) > 0]
        pop = sum(float(r["ghsl_population_2025"]) for r in weighted)
        single = sum(1 for r in ms if pm[r["mahalla_id"]]["single_cell"] == "1")
        vals = []
        for y in YEARS:
            xs = [(float(r["ghsl_population_2025"]), float(pm[r["mahalla_id"]][f"pm25_{y}"]))
                  for r in weighted]
            mean = sum(w * x for w, x in xs) / pop
            sd = math.sqrt(sum(w * (x - mean) ** 2 for w, x in xs) / pop)
            vals.append(round(mean, 2))
            rows.append({
                "district_code": code, "year": y,
                "pm25_population_weighted_ugm3": round(mean, 2),
                "pm25_population_weighted_sd": round(sd, 2),
                "mahalla_min": min(x for _, x in xs), "mahalla_max": max(x for _, x in xs),
                "mahallas": len(ms), "mahallas_weighted": len(weighted),
                "population_weight_ghsl2025": round(pop),
                "single_cell_mahallas": single,
            })
        series[code] = vals
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    meta = {
        "indicator": "pm25_exposure_population_weighted",
        "unit": "µg/m³", "years": YEARS,
        "source": "ACAG V6.GL.03 satellite-derived surface PM2.5 (Shen et al., Washington University in St. Louis), via Sobirbe/ochiq-mahalla research/air_quality/mahalla_pm25.csv; CC BY 4.0. Exact citation/DOI unverified.",
        "weights": "GHSL GHS-POP 2025 modelled population by mahalla (ochiq-mahalla research_display_wide), fixed for all years; not an official count.",
        "method": "Population-weighted mean of mahalla annual PM2.5 within each district. 204 districts + 1 combined group (1714401+1714212 Namangan city + Namangan district, published combined, never split). Modelled estimate, not station measurement. Not comparable with current Open-Meteo/CAMS PM2.5; do not splice.",
        "districts": series,
    }
    Path(out_json).write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(series)} district groups, {len(rows)} rows, mahallas {len(wide)}")

if __name__ == "__main__":
    main(*sys.argv[1:5])
