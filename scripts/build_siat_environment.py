"""Phase 7.1: inventory SIAT Environment/ecology (section 3) and publish
admitted official environmental indicators.

Fetches the SIAT catalogue tree, verifies the geography of every leaf
dataset in section 3 (Environment and ecology statistics), writes the
inventory to docs/SIAT_ENV_INVENTORY.md, and publishes only indicators
passing the admission test (docs/ROADMAP.md):

- district_measured: sewage/gas/hot-water/heating provision (district rows for all 206 districts);
- regional_context: emissions, protected areas, forest area, solid waste
  removed, waste taken to recycling, waste collection points (region rows
  only; never copied into districts);
- national_context: total water withdrawal (national row only).

Everything else is catalogued in the inventory with its geography and
reason for non-publication. Missing values stay missing, never zero.
Run from repository root: python3 scripts/build_siat_environment.py
"""
import csv
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Ochiq Tuman research/1.0"}

# indicator_id -> (SIAT dataset id, spatial_support, unit, polarity)
SELECTED = {
    "sewage_share": (1242, "district_measured", "%", "higher_better"),
    "gas_share": (1243, "district_measured", "%", "higher_better"),
    "hot_water_share": (3196, "district_measured", "%", "higher_better"),
    "heating_share": (3197, "district_measured", "%", "higher_better"),
    "air_pollutant_emissions": (1569, "regional_context", "thousand tons", "higher_worse"),
    "protected_areas": (1570, "regional_context", "thousand hectares", "higher_better"),
    "forest_area": (3502, "regional_context", "thousand hectares", "higher_better"),
    "solid_waste_removed": (3748, "regional_context", "thousand cubic meters", "neutral"),
    "waste_to_recycling": (3744, "regional_context", "tonne", "neutral"),
    "waste_collection_points": (3753, "regional_context", "units", "neutral"),
    "water_withdrawal_total": (3505, "national_context", "million cubic meters", "neutral"),
}
# Excluded after admission review: housing area per capita (3198) is zero
# for every district from 2019 (discontinued/placeholder), and sewage
# provision (1242) is zero for every district 2010-2015 (placeholder
# years dropped below; zero is never published as a measured value there).
DROP_YEARS = {"sewage_share": set(range(2010, 2016))}
REGION_CODES = {"1735", "1703", "1706", "1708", "1710", "1712", "1714",
                "1718", "1722", "1724", "1727", "1730", "1733", "1726"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=90) as r:
        if not r.geturl().startswith("https://api.siat.stat.uz/"):
            raise ValueError(f"unexpected redirect {r.geturl()}")
        return json.loads(r.read())


def fetch_dataset(dataset_id):
    meta = get(f"https://api.siat.stat.uz/sdmx/{dataset_id}/table/download/?download_format=json")
    obj = get(meta["file"])
    return meta, obj[0]


def main():
    panel = list(csv.DictReader(open(ROOT / "data/SIAT_panel.csv", encoding="utf-8-sig")))
    district_codes = {r["soato_code"] for r in panel}
    assert len(district_codes) == 206

    catalogue = get("https://api.siat.stat.uz/sdmx/")
    section = [r for r in catalogue["results"] if r["code"].startswith("3.")][0]
    leaves = []

    def walk(node, path=""):
        p = f"{path} > {node['name_en']}" if path else node["name_en"]
        if not node.get("children"):
            leaves.append((node, p))
        for child in node.get("children") or []:
            walk(child, p)

    walk(section)
    assert len(leaves) == 74, f"expected 74 section-3 datasets, got {len(leaves)}"

    def inventory_one(item):
        node, path = item
        meta, data = fetch_dataset(node["id"])
        rows = data["data"]
        codes = [str(r.get("Code", "")).strip() for r in rows]
        years = sorted({k for r in rows for k in r if len(k) == 4 and k.isdigit()})
        md = {m.get("name_en"): m.get("value_en") for m in data["metadata"] if m.get("value_en")}
        district_rows = sum(c in district_codes for c in codes)
        if district_rows:
            geography = "district"
        elif set(codes) <= REGION_CODES | {"1700"} and len(codes) > 1:
            geography = "regional"
        elif codes == ["1700"]:
            geography = "national"
        else:
            geography = "other"
        return {
            "id": node["id"], "code": node["code"], "name_en": node["name_en"],
            "name_uz": node.get("name_uz"), "name_ru": node.get("name_ru"),
            "name_uzc": node.get("name_uzc"), "path": path, "rows": len(rows),
            "district_rows": district_rows, "geography": geography,
            "years": [int(years[0]), int(years[-1])] if years else None,
            "unit": md.get("Unit of measurement"),
            "periodicity": md.get("Periodicity"),
            "updated_at": meta.get("updated_at"),
            "_data": data,
        }

    with ThreadPoolExecutor(max_workers=3) as pool:
        inventory = list(pool.map(inventory_one, leaves))

    selected_ids = {v[0]: k for k, v in SELECTED.items()}
    records = []
    for entry in inventory:
        iid = selected_ids.get(entry["id"])
        if not iid:
            continue
        _, support, unit, polarity = SELECTED[iid]
        assert entry["geography"] == {"district_measured": "district",
                                       "regional_context": "regional",
                                       "national_context": "national"}[support], \
            f"{iid}: geography {entry['geography']} != {support}"
        for row in entry["_data"]["data"]:
            code = str(row.get("Code", "")).strip()
            if support == "district_measured" and code not in district_codes:
                continue
            if support == "regional_context" and code not in REGION_CODES:
                continue
            if support == "national_context" and code != "1700":
                continue
            for year, val in row.items():
                if not (len(year) == 4 and year.isdigit()):
                    continue
                if val is None or str(val).strip() in ("", "-", "—", "…"):
                    continue
                if int(year) in DROP_YEARS.get(iid, set()):
                    continue
                records.append({
                    "indicator_id": iid, "siat_dataset_id": entry["id"],
                    "spatial_support": support, "geography_code": code,
                    "year": int(year), "value": float(str(val).replace(",", ".")),
                    "unit": unit,
                })
    records.sort(key=lambda r: (r["indicator_id"], r["geography_code"], r["year"]))
    assert records, "no selected records"
    # Remove pre-formation amenity rows and placeholder zeros
    # (docs/DATA_CORRECTIONS.md); missing stays missing, never zero.
    from data_corrections import clean_amenity_records
    records, dropped = clean_amenity_records(records)
    print(f"amenity corrections: dropped {len(dropped)} placeholder rows")

    # Coverage guards: district indicators must cover all 206 districts.
    for iid, (_, support, _, _) in SELECTED.items():
        codes = {r["geography_code"] for r in records if r["indicator_id"] == iid}
        if support == "district_measured":
            assert codes == district_codes, f"{iid}: {len(codes)} districts"
        elif support == "regional_context":
            assert codes <= REGION_CODES and len(codes) >= 13, f"{iid}: {codes}"

    with open(ROOT / "data/environment_official.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)

    latest = {}
    for r in records:
        key = (r["indicator_id"], r["geography_code"])
        if key not in latest or r["year"] > latest[key]["year"]:
            latest[key] = r
    payload = {
        "source": "SIAT — National Statistics Agency of Uzbekistan (section 3, Environment and ecology statistics)",
        "licence": "Official aggregate statistics reusable with attribution (see docs/DATA_POLICY.md)",
        "retrieved": time.strftime("%Y-%m-%d"),
        "note": "Regional/national context values are published at their native geography and must never be copied into districts.",
        "indicators": {
            iid: {"siat_dataset_id": sid, "spatial_support": support, "unit": unit,
                  "polarity": polarity,
                  "source_url": f"https://siat.stat.uz/data/{sid}/",
                  "latest": {code: [latest[(iid, code)]["year"], latest[(iid, code)]["value"]]
                             for (i2, code) in latest if i2 == iid}}
            for iid, (sid, support, unit, polarity) in SELECTED.items()
        },
    }
    (ROOT / "data/environment_official.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [
        "# SIAT environment inventory (Phase 7.1)", "",
        "Every leaf dataset in SIAT section 3 (Environment and ecology",
        "statistics), with verified geography. Generated by",
        "`scripts/build_siat_environment.py`; retrieved "
        + payload["retrieved"] + ".", "",
        "Admission: district datasets with an environmental/living-conditions",
        "interpretation are published as `district_measured`; key regional",
        "series as `regional_context` and national series as",
        "`national_context` (never copied into districts). Housing-stock",
        "composition counts are catalogued but not published (Phase 8.3",
        "social infrastructure scope).", "",
        "| SIAT id | Code | Indicator | Geography | Years | Unit | Status |",
        "|---|---|---|---|---|---|---|",
    ]
    for e in inventory:
        iid = selected_ids.get(e["id"])
        if iid:
            status = f"published: {iid} ({SELECTED[iid][1]})"
        elif e["geography"] == "district":
            status = ("catalogued: zero placeholders from 2019, discontinued" if e["id"] == 3198 else "catalogued: housing-stock composition, Phase 8.3 scope")
        else:
            status = f"catalogued: {e['geography']} only, not published"
        years = f"{e['years'][0]}–{e['years'][1]}" if e["years"] else "—"
        name = e["name_en"].replace("|", "/")
        lines.append(f"| {e['id']} | {e['code']} | {name} | {e['geography']} "
                     f"| {years} | {e['unit'] or '—'} | {status} |")
    (ROOT / "docs/SIAT_ENV_INVENTORY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    from collections import Counter
    print("inventory", len(inventory), Counter(e["geography"] for e in inventory))
    print("records", len(records))
    for iid in SELECTED:
        rows = [r for r in records if r["indicator_id"] == iid]
        print(iid, len(rows), min(r["year"] for r in rows), max(r["year"] for r in rows),
              len({r["geography_code"] for r in rows}))


if __name__ == "__main__":
    main()
