#!/usr/bin/env python3
"""Documented data corrections applied on top of published SIAT series.

Single source of truth for the corrections found by the 2026-12-25
critical review (see docs/DATA_CORRECTIONS.md). Imported by
scripts/build_siat_environment.py so a rebuild cannot reintroduce
placeholder rows, and run directly to repair the committed panel /
environment files in place (idempotent):

    python3 scripts/data_corrections.py

Corrections:
1. Dwellings code swap: Chilonzor (1726294) apartment dwellings were 0
   for 2010-2018 while the exact values (total - individual houses,
   e.g. 60,014 in 2010) sat on Yangihayot (1726292), a district formed
   in 2020. The identity total = apartment + individual holds for
   every other district-year, so the values are moved back to
   Chilonzor and Yangihayot's pre-formation cells are nulled.
2. Investment: Asaka (1703224) total was 0 for 2011-2025 with a
   positive per-capita series -> total nulled (placeholder zero).
   The 2016 per-capita series is inconsistent with the 2016 total
   (median pc / (total/pop) = 1.307; pc-implied national total is
   ~125% of the published national total while the district totals
   sum to ~98%), so 2016 per-capita values are nulled and the total
   kept. Other pre-2017 years keep both official series with the
   identity caveat documented; from 2017 the ratio is ~0.99.
3. Housing amenities (gas/sewage/hot-water/heating shares): rows for
   district-years before the district legally existed are removed
   (including non-zero values assigned to not-yet-formed districts),
   as are placeholder zeros: leading zero runs before the first
   positive value, interior zeros flanked by positives, and a
   trailing zero after a >10pp value. Persistent all-zero gas
   (Tomdi) and Norin's trailing zeros after a decline to 3.8% are
   kept as possibly genuine and allowlisted in the checker.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Legal formation year (docs/ADMIN_HISTORY.md). Bandixon was abolished
# 2010-12-04 and re-established 2019-11-30, so 2011-2019 rows are
# pre-formation; its 2010 row predates abolition.
LEGAL_FORMATION = {
    "1710405": 2017,  # Shahrisabz city
    "1733406": 2017,  # Xiva city
    "1735228": 2017,  # Taxiatosh
    "1727265": 2017,  # Toshkent district
    "1727415": 2017,  # Ohangaron city
    "1727424": 2017,  # Yangiyo'l city
    "1712412": 2019,  # G'ozg'on city
    "1735209": 2019,  # Bo'zatov
    "1733221": 2020,  # Tuproqqal'a
    "1726292": 2020,  # Yangihayot
    "1710240": 2022,  # Ko'kdala
}
AMENITIES = ("gas_share", "sewage_share", "hot_water_share", "heating_share")
# Gas zeros kept as possibly genuine: Tomdi (all years, desert district
# with no gas network reported) and Norin 2022-2025 (after 3.8% in 2021).
KEPT_GAS_ZEROS = {("1712244", y) for y in range(2010, 2026)} | {
    ("1714216", y) for y in range(2022, 2026)}


def pre_formation(code, year):
    if code == "1722203":  # Bandixon abolished interval
        return 2011 <= year <= 2019
    return code in LEGAL_FORMATION and year < LEGAL_FORMATION[code]


def clean_amenity_records(records):
    """Drop pre-formation and placeholder-zero amenity rows.

    records: iterable of dicts with indicator_id, geography_code,
    year, value. Non-amenity records pass through untouched.
    Returns (kept, dropped) where dropped is a list of
    (indicator_id, code, year, reason).
    """
    records = list(records)
    by_series = defaultdict(list)
    for r in records:
        if r["indicator_id"] in AMENITIES:
            by_series[(r["indicator_id"], r["geography_code"])].append(r)
    drop = {}
    for (iid, code), rows in by_series.items():
        rows = sorted(rows, key=lambda r: int(r["year"]))
        vals = [float(r["value"]) for r in rows]
        first_pos = next((i for i, v in enumerate(vals) if v > 0), None)
        for i, r in enumerate(rows):
            year, v = int(r["year"]), vals[i]
            reason = None
            if pre_formation(code, year):
                reason = "pre-formation"
            elif v == 0 and (code, year) not in KEPT_GAS_ZEROS:
                if first_pos is not None and i < first_pos:
                    reason = "leading placeholder zero"
                elif (any(x > 0 for x in vals[:i])
                      and any(x > 0 for x in vals[i + 1:])):
                    reason = "interior placeholder zero"
                elif (i > 0 and vals[i - 1] > 10
                      and not any(x > 0 for x in vals[i + 1:])):
                    reason = "trailing placeholder zero"
            if reason:
                drop[id(r)] = (iid, code, year, reason)
    kept = [r for r in records if id(r) not in drop]
    return kept, sorted(drop.values())


def correct_panel(rows):
    """Apply panel corrections in place; return list of changes."""
    changes = []
    by_key = {(r["soato_code"], int(r["year"])): r for r in rows}
    # 1. Dwellings swap Chilonzor <-> Yangihayot, 2010-2018.
    for year in range(2010, 2019):
        chil = by_key.get(("1726294", year))
        yang = by_key.get(("1726292", year))
        if not chil or not yang:
            continue
        yang_val = yang["dwellings_apartment_buildings"].strip()
        if yang_val and chil["dwellings_apartment_buildings"].strip() in ("0", ""):
            total = float(chil["dwellings_total"])
            indiv = float(chil["dwellings_individual_houses"])
            assert abs(total - indiv - float(yang_val)) < 1, (
                f"dwellings identity fails {year}: {total}-{indiv}!={yang_val}")
            chil["dwellings_apartment_buildings"] = yang_val
            yang["dwellings_apartment_buildings"] = ""
            changes.append(f"dwellings {year}: {yang_val} Yangihayot->Chilonzor")
    # 2a. Asaka investment total placeholder zeros.
    for r in rows:
        if (r["soato_code"] == "1703224"
                and r["investment_fixed_assets"].strip() in ("0", "0.0")
                and r["investment_fixed_assets_pc"].strip()):
            r["investment_fixed_assets"] = ""
            changes.append(f"Asaka {r['year']}: investment total 0 -> missing")
    # 2b. 2016 investment per-capita inconsistent with total (see doc).
    for r in rows:
        if int(r["year"]) == 2016 and r["investment_fixed_assets_pc"].strip():
            r["investment_fixed_assets_pc"] = ""
            changes.append(f"{r['soato_code']} 2016: investment pc -> missing")
    return changes


def main():
    panel_path = ROOT / "data/SIAT_panel.csv"
    with open(panel_path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)
    changes = correct_panel(rows)
    with open(panel_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    print(f"panel: {len(changes)} corrections")

    env_path = ROOT / "data/environment_official.csv"
    with open(env_path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        efields = reader.fieldnames
        erecords = list(reader)
    kept, dropped = clean_amenity_records(erecords)
    with open(env_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=efields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(kept)
    from collections import Counter
    print(f"environment_official: dropped {len(dropped)} rows "
          f"{dict(Counter(d[3] for d in dropped))} "
          f"by indicator {dict(Counter(d[0] for d in dropped))}")

    # Refresh latest-value JSON from the cleaned CSV.
    jpath = ROOT / "data/environment_official.json"
    payload = json.loads(jpath.read_text(encoding="utf-8"))
    latest = {}
    for r in kept:
        key = (r["indicator_id"], r["geography_code"])
        if key not in latest or int(r["year"]) > latest[key][0]:
            latest[key] = [int(r["year"]), float(r["value"])]
    for iid, meta in payload["indicators"].items():
        meta["latest"] = {code: v for (i2, code), v in sorted(latest.items())
                          if i2 == iid}
    payload["note"] = (
        "Regional/national context values are published at their native "
        "geography and must never be copied into districts. Housing-"
        "amenity rows before a district legally existed and placeholder "
        "zeros are removed (scripts/data_corrections.py, "
        "docs/DATA_CORRECTIONS.md); missing stays missing, never zero.")
    jpath.write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                     encoding="utf-8")
    print("environment_official.json latest refreshed")

    # Refresh registry coverage for panel + amenity indicators.
    reg_path = ROOT / "data/indicator_registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    for ind in reg["indicators"]:
        iid = ind["indicator_id"]
        if iid in fields:
            vals = [r for r in rows if r[iid].strip() != ""]
            codes = {r["soato_code"] for r in vals}
        elif iid in AMENITIES:
            vals = [r for r in kept if r["indicator_id"] == iid]
            codes = {r["geography_code"] for r in vals}
        else:
            continue
        ind["coverage"] = {
            "districts_with_data": len(codes), "districts_total": 206,
            "observations": len(vals),
            "years": [int(min(r["year"] for r in vals)),
                      int(max(r["year"] for r in vals))]}
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    print("registry coverage refreshed")


if __name__ == "__main__":
    main()
