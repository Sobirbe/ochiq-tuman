"""Regression guard: fail if territories, indicators, observations or values disappear or change.

  python3 scripts/check_baseline.py            compare with data/maintenance/baseline.json
  python3 scripts/check_baseline.py --update   record a new baseline after a documented change
"""
import csv, hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / "data/maintenance/baseline.json"


def snapshot():
    panel = list(csv.DictReader(open(ROOT / "data/SIAT_panel.csv", encoding="utf-8")))
    keys = [(r["soato_code"], r["year"]) for r in panel]
    assert len(keys) == len(set(keys)), "duplicate district-year rows in SIAT_panel.csv"
    meta = {"soato_code", "year", "district_name_uz_lat"}
    columns = {}
    for col in panel[0]:
        if col in meta:
            continue
        cells = sorted((r["soato_code"], r["year"], r[col]) for r in panel if r[col] != "")
        columns[col] = {"observations": len(cells),
                        "years": sorted({y for _, y, _ in cells}),
                        "sha256": hashlib.sha256(json.dumps(cells).encode()).hexdigest()[:16]}
    reg = json.load(open(ROOT / "data/indicator_registry.json", encoding="utf-8"))
    items = reg["indicators"] if isinstance(reg, dict) else reg
    comp = json.load(open(ROOT / "data/composite.json", encoding="utf-8"))
    return {"soato_codes": sorted({r["soato_code"] for r in panel}),
            "panel_columns": columns,
            "registry": {i.get("id") or i.get("indicator_id"): i.get("unit") for i in items},
            "composite": {c: [d["score"], d["rank"]] for c, d in comp["districts"].items()}}


def main():
    now = snapshot()
    if "--update" in sys.argv:
        PATH.write_text(json.dumps(now, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
        print("baseline updated")
        return
    old = json.loads(PATH.read_text(encoding="utf-8"))
    bad = []
    for key in ("soato_codes", "registry", "composite"):
        if now[key] != old[key]:
            bad.append(f"{key} changed")
    for col, was in old["panel_columns"].items():
        if now["panel_columns"].get(col) != was:
            bad.append(f"panel column {col} changed or removed")
    if bad:
        sys.exit("BASELINE: " + "; ".join(bad) + " (run --update only if intended and documented)")
    print(f"baseline OK: {len(now['soato_codes'])} territories, {len(now['registry'])} indicators, "
          f"{sum(c['observations'] for c in now['panel_columns'].values())} panel observations")


main()
