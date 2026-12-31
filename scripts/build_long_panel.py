"""Long-format (one row per district, indicator, year) export of the SIAT district panel.

Writes data/SIAT_panel_long.csv.gz. Only observed values are written; a missing
observation has no row. Run from the repository root.
"""
import csv, gzip, io, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["soato", "district_name", "region_code", "region_name", "territory_type",
          "indicator_id", "indicator_name", "year", "value", "unit", "geographic_level",
          "measurement_type", "source_id", "source_url", "quality_flag", "comparability_note"]
BREAKS = {"1708220": 2018, "1710242": 2023, "1710245": 2018, "1722215": 2020, "1726283": 2021,
          "1726292": 2022, "1727212": 2018, "1727237": 2018, "1727253": 2018, "1727259": 2018,
          "1733220": 2021, "1733226": 2018, "1735212": 2020, "1735236": 2018}


def note(code, indicator, year):
    notes = []
    if indicator == "unemployment":
        notes.append("method changed in 2018" + ("; this year is on the old method" if year < 2018 else ""))
    if indicator.startswith("doctors_") and year >= 2025:
        notes.append("sharp 2025 change not explained by the source")
    if code in BREAKS:
        notes.append(f"boundary change in {BREAKS[code]}")
    return "; ".join(notes)


def main():
    reg = json.loads((ROOT / "data/indicator_registry.json").read_text("utf-8"))
    reg = {i["indicator_id"]: i for i in (reg["indicators"] if isinstance(reg, dict) else reg)}
    names = json.loads((ROOT / "data/district_names.json").read_text("utf-8"))
    regions = {r["code"]: r["name_uz_lat"] for r in names["regions"]}
    districts = {d["soato_code"]: d["name_uz_lat"] for d in names["districts"]}
    panel = list(csv.DictReader(open(ROOT / "data/SIAT_panel.csv", encoding="utf-8")))
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(FIELDS)
    count = 0
    for indicator in [c for c in panel[0] if c in reg]:
        m = reg[indicator]
        for r in panel:
            if r[indicator] == "":
                continue
            code, year = r["soato_code"], int(r["year"])
            name = " ".join(districts[code].split())
            kind = "city" if name.endswith("şahri") else ("city district" if code.startswith("1726") else "district")
            w.writerow([code, name, code[:4], regions[code[:4]], kind, indicator, m["labels"]["en"], year,
                        r[indicator], m["unit"], m["spatial_support"], m.get("observation_type", ""),
                        m.get("official_code", ""), m.get("source_url", ""), m.get("quality_flag", ""),
                        note(code, indicator, year)])
            count += 1
    with open(ROOT / "data/SIAT_panel_long.csv.gz", "wb") as fh:
        with gzip.GzipFile(filename="", fileobj=fh, mode="wb", mtime=0) as gz:
            gz.write(out.getvalue().encode("utf-8"))
    print(f"{count} rows, {(ROOT / 'data/SIAT_panel_long.csv.gz').stat().st_size} bytes")


main()
