"""Phase 8.2: inventory SIAT Economic statistics (section 1) and publish
admitted economic indicators.

Fetches the SIAT catalogue, verifies the geography of every *annual* leaf
dataset in section 1 (507 datasets at last run; monthly/quarterly and
breakdown datasets are catalogued by count, not geography-verified), writes
docs/SIAT_ECON_INVENTORY.md, and publishes only indicators passing the
admission test (docs/ROADMAP.md):

- district_measured (appended as columns to data/SIAT_panel.csv +
  data/SIAT_dictionary.csv so the profile and history explorer pick them
  up): industrial production + physical-volume index, fixed-asset
  investment (+ per capita), construction works, commissioned housing
  area, market services output, exports (+ per capita), imports,
  operating/new small businesses.
- regional_context (data/economy_context.csv/.json, embedded in
  index.html): GRP volume and growth (never GRP per capita on the
  profile, never substituted for district GRP), agriculture output per
  capita and growth.

Nominal (current-price) series are labelled as such; nominal growth is
never presented as real growth. A published zero for a district that did
not yet exist that year (population missing in the panel) becomes missing;
other zeros are kept as measured (e.g. no recorded exports). District
agriculture output (1481) is excluded: its 205 district rows are zero for
every district and year (placeholder), so agriculture is regional context.

Run from repository root: python3 scripts/build_siat_economy.py
"""
import csv
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Ochiq Tuman research/1.0"}
REGION_CODES = {"1735", "1703", "1706", "1708", "1710", "1712", "1714",
                "1718", "1722", "1724", "1727", "1730", "1733", "1726"}

# indicator_id -> (SIAT id, unit, polarity, labels uz/cy/kaa/ru/en)
DISTRICT = {
    "industry_output": (552, "billion UZS, current prices", "higher_better", {
        "uz-Latn": "Sanoat ishlab chiqarishi (mlrd so‘m, joriy narxlarda)",
        "uz-Cyrl": "Саноат ишлаб чиқариши (млрд сўм, жорий нархларда)",
        "kaa": "Sanaat óndirisi (mlrd som, házirgi bahalarda)",
        "ru": "Промышленное производство (млрд сум, текущие цены)",
        "en": "Industrial production (billion UZS, current prices)"}),
    "industry_volume_index": (569, "% of previous year", "higher_better", {
        "uz-Latn": "Sanoat fizik hajmi indeksi (oldingi yilga, %)",
        "uz-Cyrl": "Саноат физик ҳажми индекси (олдинги йилга, %)",
        "kaa": "Sanaat fizikalıq kólemi indeksi (aldıńǵı jılǵa, %)",
        "ru": "Индекс физического объёма промышленности (% к пред. году)",
        "en": "Industrial production volume index (% of previous year)"}),
    "investment_fixed_assets": (1326, "billion UZS, current prices", "higher_better", {
        "uz-Latn": "Asosiy kapitalga investitsiyalar (mlrd so‘m, joriy narxlarda)",
        "uz-Cyrl": "Асосий капиталга инвестициялар (млрд сўм, жорий нархларда)",
        "kaa": "Tiykarǵı kapitalǵa investiciyalar (mlrd som, házirgi bahalarda)",
        "ru": "Инвестиции в основной капитал (млрд сум, текущие цены)",
        "en": "Fixed-asset investment (billion UZS, current prices)"}),
    "investment_fixed_assets_pc": (1328, "thousand UZS, current prices", "higher_better", {
        "uz-Latn": "Investitsiyalar jon boshiga (ming so‘m, joriy narxlarda)",
        "uz-Cyrl": "Инвестициялар жон бошига (минг сўм, жорий нархларда)",
        "kaa": "Investiciyalar jan basına (mıń som, házirgi bahalarda)",
        "ru": "Инвестиции на душу населения (тыс. сум, текущие цены)",
        "en": "Fixed-asset investment per capita (thousand UZS, current prices)"}),
    "construction_output": (2402, "billion UZS, current prices", "higher_better", {
        "uz-Latn": "Qurilish ishlari hajmi (mlrd so‘m, joriy narxlarda)",
        "uz-Cyrl": "Қурилиш ишлари ҳажми (млрд сўм, жорий нархларда)",
        "kaa": "Qurılıs jumısları kólemi (mlrd som, házirgi bahalarda)",
        "ru": "Объём строительных работ (млрд сум, текущие цены)",
        "en": "Construction works (billion UZS, current prices)"}),
    "housing_commissioned_area": (1905, "thousand sq m", "higher_better", {
        "uz-Latn": "Foydalanishga topshirilgan uy-joy maydoni (ming m²)",
        "uz-Cyrl": "Фойдаланишга топширилган уй-жой майдони (минг м²)",
        "kaa": "Paydalanıwǵa tapsırılǵan úy-jay maydanı (mıń m²)",
        "ru": "Введённая площадь жилья (тыс. м²)",
        "en": "Commissioned housing area (thousand sq m)"}),
    "market_services_output": (4482, "billion UZS, current prices", "higher_better", {
        "uz-Latn": "Bozor xizmatlari hajmi (mlrd so‘m, joriy narxlarda)",
        "uz-Cyrl": "Бозор хизматлари ҳажми (млрд сўм, жорий нархларда)",
        "kaa": "Bazar xızmetleri kólemi (mlrd som, házirgi bahalarda)",
        "ru": "Объём рыночных услуг (млрд сум, текущие цены)",
        "en": "Market services output (billion UZS, current prices)"}),
    "export_volume": (2360, "million USD", "higher_better", {
        "uz-Latn": "Eksport hajmi (mln AQSh dollari)",
        "uz-Cyrl": "Экспорт ҳажми (млн АҚШ доллари)",
        "kaa": "Eksport kólemi (mln AQSh dolları)",
        "ru": "Объём экспорта (млн долл. США)",
        "en": "Exports (million USD)"}),
    "export_pc": (2362, "USD", "higher_better", {
        "uz-Latn": "Eksport jon boshiga (AQSh dollari)",
        "uz-Cyrl": "Экспорт жон бошига (АҚШ доллари)",
        "kaa": "Eksport jan basına (AQSh dolları)",
        "ru": "Экспорт на душу населения (долл. США)",
        "en": "Exports per capita (USD)"}),
    "import_volume": (2361, "million USD", "neutral", {
        "uz-Latn": "Import hajmi (mln AQSh dollari)",
        "uz-Cyrl": "Импорт ҳажми (млн АҚШ доллари)",
        "kaa": "Import kólemi (mln AQSh dolları)",
        "ru": "Объём импорта (млн долл. США)",
        "en": "Imports (million USD)"}),
    "small_businesses_operating": (261, "units, at 1 January", "higher_better", {
        "uz-Latn": "Faol kichik biznes subyektlari (1-yanvar holatiga)",
        "uz-Cyrl": "Фаол кичик бизнес субъектлари (1-январ ҳолатига)",
        "kaa": "Háreketdegi kishi biznes subyektleri (1-yanvar jaǵdayına)",
        "ru": "Действующие субъекты малого бизнеса (на 1 января)",
        "en": "Operating small businesses (at 1 January)"}),
    "small_businesses_new": (264, "units per year", "higher_better", {
        "uz-Latn": "Yangi tashkil etilgan kichik biznes subyektlari",
        "uz-Cyrl": "Янги ташкил этилган кичик бизнес субъектлари",
        "kaa": "Jańa dúzilgen kishi biznes subyektleri",
        "ru": "Вновь созданные субъекты малого бизнеса",
        "en": "Newly created small businesses"}),
}
REGIONAL = {
    "grp_regional": (1299, "billion UZS, current prices", "higher_better", {
        "uz-Latn": "Yalpi hududiy mahsulot (mlrd so‘m, joriy narxlarda)",
        "uz-Cyrl": "Ялпи ҳудудий маҳсулот (млрд сўм, жорий нархларда)",
        "kaa": "Jalpi aymaqlıq ónim (mlrd som, házirgi bahalarda)",
        "ru": "Валовой региональный продукт (млрд сум, текущие цены)",
        "en": "Gross regional product (billion UZS, current prices)"}),
    "grp_growth_regional": (658, "% of previous year", "higher_better", {
        "uz-Latn": "Yalpi hududiy mahsulot o‘sishi (oldingi yilga, %)",
        "uz-Cyrl": "Ялпи ҳудудий маҳсулот ўсиши (олдинги йилга, %)",
        "kaa": "Jalpi aymaqlıq ónim ósiwi (aldıńǵı jılǵa, %)",
        "ru": "Рост валового регионального продукта (% к пред. году)",
        "en": "Gross regional product growth (% of previous year)"}),
    "agriculture_output_pc_regional": (4711, "thousand UZS, actual prices", "higher_better", {
        "uz-Latn": "Qishloq xo‘jaligi mahsuloti jon boshiga (ming so‘m, amaldagi narxlarda)",
        "uz-Cyrl": "Қишлоқ хўжалиги маҳсулоти жон бошига (минг сўм, амалдаги нархларда)",
        "kaa": "Awıl xojalıǵı ónimi jan basına (mıń som, ámeldegi bahalarda)",
        "ru": "Продукция сельского хозяйства на душу населения (тыс. сум, фактические цены)",
        "en": "Agriculture, forestry and fisheries output per capita (thousand UZS, actual prices)"}),
    "agriculture_growth_regional": (1476, "% of previous year", "higher_better", {
        "uz-Latn": "Qishloq xo‘jaligi mahsuloti o‘sishi (oldingi yilga, %)",
        "uz-Cyrl": "Қишлоқ хўжалиги маҳсулоти ўсиши (олдинги йилга, %)",
        "kaa": "Awıl xojalıǵı ónimi ósiwi (aldıńǵı jılǵa, %)",
        "ru": "Рост продукции сельского хозяйства (% к пред. году)",
        "en": "Agriculture, forestry and fisheries output growth (% of previous year)"}),
}
# District-geography datasets excluded after admission review (see inventory).
EXCLUDED = {
    1481: "district rows are zero for every district and year (placeholder); "
          "agriculture published as regional context instead",
    1474: "district rows are zero for every district and year (placeholder)",
    581: "consumer-products volume ends 2022 (discontinued)",
    602: "consumer-products growth ends 2022 (discontinued)",
    2704: "retail total duplicates published retail per capita (2706)",
    660: "regional GRP per capita not shown on district profile (Sobir's decision)",
}


def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                if not r.geturl().startswith("https://api.siat.stat.uz/"):
                    raise ValueError(f"unexpected redirect {r.geturl()}")
                return json.loads(r.read())
        except Exception:
            if attempt == 2:
                raise
            time.sleep(3)


def fetch_dataset(dataset_id):
    meta = get(f"https://api.siat.stat.uz/sdmx/{dataset_id}/table/download/?download_format=json")
    return meta, get(meta["file"])[0]


def main():
    panel_path = ROOT / "data/SIAT_panel.csv"
    panel = list(csv.DictReader(open(panel_path, encoding="utf-8-sig")))
    district_codes = {r["soato_code"] for r in panel}
    assert len(district_codes) == 206
    pop_present = {(r["soato_code"], r["year"]) for r in panel
                   if r["population"].strip() and float(r["population"]) > 0}

    catalogue = get("https://api.siat.stat.uz/sdmx/")
    section = catalogue["results"][0]
    assert section["code"].startswith("1."), section["code"]
    leaves = []

    def walk(node, path=""):
        p = f"{path} > {node['name_en']}" if path else node["name_en"]
        if not node.get("children"):
            leaves.append((node, p))
        for child in node.get("children") or []:
            walk(child, p)

    walk(section)
    annual = [(n, p) for n, p in leaves if "annual" in (n["name_en"] or "").lower()]

    def inventory_one(item):
        node, path = item
        try:
            meta, data = fetch_dataset(node["id"])
        except Exception as e:  # catalogue the failure, never guess geography
            return {"id": node["id"], "code": node["code"], "name_en": node["name_en"],
                    "path": path, "geography": "error", "error": str(e)[:160]}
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
        return {"id": node["id"], "code": node["code"], "name_en": node["name_en"],
                "path": path, "rows": len(rows), "district_rows": district_rows,
                "geography": geography,
                "years": [int(years[0]), int(years[-1])] if years else None,
                "unit": md.get("Unit of measurement"), "_data": data}

    with ThreadPoolExecutor(max_workers=6) as pool:
        inventory = list(pool.map(inventory_one, annual))
    by_id = {e["id"]: e for e in inventory}

    # --- publish district series into the panel ---
    values = {}
    for iid, (did, unit, polarity, labels) in DISTRICT.items():
        entry = by_id[did]
        assert entry["geography"] == "district", f"{iid}: {entry['geography']}"
        vals = {}
        for row in entry["_data"]["data"]:
            code = str(row.get("Code", "")).strip()
            if code not in district_codes:
                continue
            for k, v in row.items():
                if len(k) == 4 and k.isdigit() and v not in (None, ""):
                    fv = float(v)
                    if fv == 0 and (code, k) not in pop_present:
                        continue  # district did not exist yet: missing, not zero
                    vals[(code, k)] = fv
        assert vals and any(v > 0 for v in vals.values()), iid
        values[iid] = vals

    fields = list(panel[0])
    for iid in DISTRICT:
        if iid not in fields:
            fields.append(iid)
    for r in panel:
        for iid in DISTRICT:
            v = values[iid].get((r["soato_code"], r["year"]))
            r[iid] = "" if v is None else (str(int(v)) if v == int(v) else repr(v))
    with open(panel_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(panel)

    dict_path = ROOT / "data/SIAT_dictionary.csv"
    dictionary = list(csv.DictReader(open(dict_path, encoding="utf-8-sig")))
    known = {r["indicator_id"] for r in dictionary}
    for iid, (did, unit, polarity, labels) in DISTRICT.items():
        row = {"indicator_id": iid, "label": labels["en"].split(" (")[0],
               "unit": unit, "SIAT calculation": str(did),
               "series URLs": f"https://siat.stat.uz/data/{did}/"}
        if iid in known:
            dictionary = [row if r["indicator_id"] == iid else r for r in dictionary]
        else:
            dictionary.append(row)
    with open(dict_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dictionary[0]))
        w.writeheader()
        w.writerows(dictionary)

    # --- regional context file + embedded copy ---
    ctx_records, ctx = [], {"indicators": {}}
    for iid, (did, unit, polarity, labels) in REGIONAL.items():
        entry = by_id[did]
        assert entry["geography"] == "regional", f"{iid}: {entry['geography']}"
        latest = {}
        for row in entry["_data"]["data"]:
            code = str(row.get("Code", "")).strip()
            if code not in REGION_CODES:
                continue
            for k, v in row.items():
                if len(k) == 4 and k.isdigit() and v not in (None, ""):
                    fv = float(v)
                    if fv == 0 and iid.endswith("growth_regional"):
                        continue  # placeholder (e.g. Tashkent city agriculture)
                    ctx_records.append({"indicator_id": iid, "geography_code": code,
                                        "year": int(k), "value": fv, "unit": unit,
                                        "spatial_support": "regional_context",
                                        "source_url": f"https://siat.stat.uz/data/{did}/"})
                    if code not in latest or int(k) > latest[code][0]:
                        latest[code] = [int(k), fv]
        assert len(latest) >= 13 and all(v[1] > 0 for v in latest.values()), iid
        ctx["indicators"][iid] = {"unit": unit, "spatial_support": "regional_context",
                                  "polarity": polarity, "source_dataset": did,
                                  "latest": latest}
    ctx_records.sort(key=lambda r: (r["indicator_id"], r["geography_code"], r["year"]))
    with open(ROOT / "data/economy_context.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ctx_records[0]))
        w.writeheader()
        w.writerows(ctx_records)
    (ROOT / "data/economy_context.json").write_text(
        json.dumps(ctx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    index_path = ROOT / "index.html"
    html = index_path.read_text(encoding="utf-8")
    block = "/*ECONCTX_START*/const ECONCTX=" + json.dumps(
        ctx, ensure_ascii=False, separators=(",", ":")) + ";/*ECONCTX_END*/"
    if "/*ECONCTX_START*/" in html:
        html = re.sub(r"/\*ECONCTX_START\*/.*?/\*ECONCTX_END\*/", block, html, flags=re.S)
    else:
        html = html.replace("const HIST=", block + "\nconst HIST=", 1)
    index_path.write_text(html, encoding="utf-8")

    # --- registry ---
    reg_path = ROOT / "data/indicator_registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    existing = {i["indicator_id"]: i for i in reg["indicators"]}
    for group, support in ((DISTRICT, "district_measured"),
                           (REGIONAL, "regional_context")):
        for iid, (did, unit, polarity, labels) in group.items():
            if support == "district_measured":
                vals = values[iid]
                coverage = {"districts_with_data": len({c for c, _ in vals}),
                            "districts_total": 206, "observations": len(vals),
                            "years": [min(int(y) for _, y in vals),
                                      max(int(y) for _, y in vals)]}
            else:
                recs = [r for r in ctx_records if r["indicator_id"] == iid]
                coverage = {"districts_with_data": 0, "districts_total": 206,
                            "observations": len(recs),
                            "years": [min(r["year"] for r in recs),
                                      max(r["year"] for r in recs)]}
            entry = {
                "indicator_id": iid, "theme": "economy", "tier": "extended"
                if support == "district_measured" else "context",
                "spatial_support": support, "unit": unit, "polarity": polarity,
                "quality_flag": "official",
                "source": "SIAT — National Statistics Agency of Uzbekistan",
                "source_urls": [f"https://siat.stat.uz/data/{did}/"],
                "calculation": str(did),
                "licence": "Official aggregate statistics reusable with attribution "
                           "(see docs/DATA_POLICY.md)",
                "coverage": coverage,
                "update_frequency": "annual (SIAT publication cycle)",
                "update_path": "scripts/build_siat_economy.py (Phase 8.2)",
                "labels": labels, "definition": None,
                "definition_status": "pending — formal five-language definitions in "
                                     "Phase 13.1; Karakalpak labels pending native review",
            }
            if iid in existing:
                reg["indicators"] = [entry if i["indicator_id"] == iid else i
                                     for i in reg["indicators"]]
            else:
                reg["indicators"].append(entry)
    # Phase 14.0 QA: never wipe Phase 13.1 definitions on regeneration.
    _old_path = reg_path
    if _old_path.exists():
        _old = {i["indicator_id"]: i for i in
                json.loads(_old_path.read_text(encoding="utf-8"))["indicators"]}
        for _ind in reg["indicators"]:
            _prev = _old.get(_ind["indicator_id"])
            if _prev and _prev.get("definition") and not _ind.get("definition"):
                _ind["definition"] = _prev["definition"]
                _ind["definition_status"] = _prev["definition_status"]
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")

    # --- inventory document ---
    from collections import Counter
    geo_counts = Counter(e["geography"] for e in inventory)
    sections = {}
    for node, path in leaves:
        sec = path.split(" > ")[1]
        sections.setdefault(sec, [0, 0])
        sections[sec][0] += 1
    for e in inventory:
        sec = e["path"].split(" > ")[1]
        sections[sec][1] += 1
    selected_ids = {v[0]: k for k, v in {**DISTRICT, **REGIONAL}.items()}
    lines = [
        "# SIAT economic statistics inventory (Phase 8.2)", "",
        "Generated by `scripts/build_siat_economy.py`. Section 1 (Economic",
        f"statistics) has {len(leaves)} leaf datasets; the {len(annual)} annual ones",
        "were geography-verified at source (district rows matched against the",
        "206 SOATO codes, regional rows against the 14 region codes). Monthly,",
        "quarterly and breakdown datasets are catalogued by count only.",
        "",
        f"Annual geography: district {geo_counts['district']}, regional "
        f"{geo_counts['regional']}, national {geo_counts['national']}, other "
        f"(activity/ownership breakdowns etc.) {geo_counts['other']}, "
        f"errors {geo_counts['error']}.",
        "",
        "| Subsection | Leaf datasets | Annual, geography-verified |",
        "|---|---|---|",
    ]
    for sec, (total, ann) in sections.items():
        lines.append(f"| {sec} | {total} | {ann} |")
    lines += [
        "",
        "## Published (admission test passed)", "",
        "District series are columns in `data/SIAT_panel.csv`; regional context",
        "is in `data/economy_context.csv`. Nominal series are at current/actual",
        "prices and labelled as such — nominal growth is not real growth; the",
        "physical-volume and growth-rate indices are the real-terms companions.",
        "A zero for a district that did not yet exist that year is published as",
        "missing; other zeros are kept as measured. Series breaks from boundary",
        "changes are flagged by the administrative crosswalk (Phase 8.1), never",
        "spliced. District GRP is not published anywhere in SIAT and remains a",
        "gap; regional GRP is regional context only, and GRP per capita is not",
        "shown on the district profile (Sobir's decision).",
        "",
        "| Indicator | SIAT dataset | Geography | Years | Unit |",
        "|---|---|---|---|---|",
    ]
    for iid, (did, unit, polarity, labels) in {**DISTRICT, **REGIONAL}.items():
        e = by_id[did]
        lines.append(f"| {iid} | [{did}](https://siat.stat.uz/data/{did}/) | "
                     f"{e['geography']} | {e['years'][0]}–{e['years'][1]} | {unit} |")
    lines += ["", "## Excluded after admission review", ""]
    for did, reason in EXCLUDED.items():
        e = by_id.get(did, {})
        lines.append(f"- [{did}](https://siat.stat.uz/data/{did}/) "
                     f"{e.get('name_en', '')}: {reason}.")
    lines += [
        "- Remaining district annual datasets are breakdowns (services by",
        "  activity, enterprises by legal form/activity, commissioned schools/",
        "  hospitals/networks) catalogued below for later phases; headline",
        "  totals were preferred for the profile.",
        "",
        "## District-level annual datasets (all geography-verified)", "",
        "| SIAT dataset | Years | Unit | Name |", "|---|---|---|---|",
    ]
    for e in sorted((e for e in inventory if e["geography"] == "district"),
                    key=lambda e: e["code"]):
        mark = " **published**" if e["id"] in selected_ids else ""
        lines.append(f"| [{e['id']}](https://siat.stat.uz/data/{e['id']}/){mark} | "
                     f"{e['years'][0]}–{e['years'][1]} | {e.get('unit') or ''} | "
                     f"{e['name_en']} |")
    lines += ["", "## Regional / national / other annual datasets (counts)", "",
              f"Regional {geo_counts['regional']}, national {geo_counts['national']}, "
              f"other {geo_counts['other']} — headline regional series published as",
              "context above; the rest are breakdowns by activity, ownership,",
              "financing source or product, catalogued here by count and available",
              "in SIAT section 1 for later phases (8.3 social infrastructure uses",
              "the commissioned-schools/hospitals district series).", ""]
    (ROOT / "docs/SIAT_ECON_INVENTORY.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"leaves {len(leaves)} annual {len(annual)} geography {dict(geo_counts)}")
    for iid, vals in values.items():
        print(iid, len(vals), "obs", len({c for c, _ in vals}), "districts",
              min(y for _, y in vals), max(y for _, y in vals))
    print("regional context records", len(ctx_records))


if __name__ == "__main__":
    main()
