"""Phase 9.0: public finance inventory and admitted context series.

Headline finding: no district-level budget revenue/expenditure series
passing the admission test was found in freely accessible structured
sources. SIAT has no finance section (catalogue searched 2026-12-23:
3,277 leaf datasets; budget-named datasets are national COFOG
expenditure by function, SIAT 4774 education / 4771 health, budgetary
central government actuals 2016-2025). OpenBudget (openbudget.uz)
publishes local-budget execution and budget-organisation expenditure
but blocks automated access (HTTP 403) and offers no documented public
API/bulk download found; district approved budgets and execution
reports exist only as individual kengash decisions (regulation.gov.uz /
e-qaror), i.e. approved plans and scattered quarterly reports, not a
comparable district panel. Those are catalogued as a gap, never
scraped into a pseudo-panel mixing plans with execution.

Published instead, at honest geography:
- regional_context: local-budget executed revenue, expenditure and
  interbudgetary transfers by region, annual 2018 and 2023 (sparse
  years as published by the Ministry of Economy and Finance on
  gov.uz/imv; no interpolation), plus derived own-revenue coverage
  (revenue/expenditure), transfer share of expenditure, and
  expenditure per capita (population base: SIAT panel district
  populations summed to region, same year).
- national_context: budgetary central government actual expenditure
  on education and health (SIAT 4774/4771, COFOG/GFSM 2014, sum of
  functional components), 2016-2025, nominal. Coverage breaks are
  visible in the source (e.g. secondary education 2019->2020) and are
  flagged, not smoothed.

Execution, approved allocations and forecasts are kept distinct:
everything published here is execution (actuals). Approved district
budget parameters found in kengash decisions are plans and are NOT
published as execution.

Run from repository root: python3 scripts/build_public_finance.py
"""
import csv
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Ochiq Tuman research/1.0"}
REGION_CODES = ["1735", "1703", "1706", "1708", "1710", "1712", "1714",
                "1718", "1722", "1724", "1727", "1730", "1733", "1726"]
# Annual local-budget execution by region, million UZS:
# (revenue, expenditure, interbudgetary transfer), in REGION_CODES order.
# Transcribed from Ministry of Economy and Finance tables on gov.uz;
# row sums reproduce the published totals exactly (2018: 22,944,271.2 /
# 36,035,751.5 / 13,091,480.3; 2023: 55,728,928.3 / 101,740,668.0 /
# 46,011,739.7) and transfer = expenditure - revenue per region.
MEF_REGIONAL = {
    2018: {
        "url": "https://gov.uz/en/imv/sections/view/73017",
        "rows": [(2241144, 2681604, 440460.4), (1708991, 2925060, 1216069.1),
                 (1383028, 2186634, 803606.7), (948320, 1849258, 900938.2),
                 (2341111, 2994858, 653746.8), (1217136, 1571353, 354217.0),
                 (1360014, 2602011, 1241997.5), (1970792, 3500236, 1529443.2),
                 (1378330, 2590652, 1212321.3), (710221, 1184635, 474413.8),
                 (1949310, 3023202, 1073891.9), (1833194, 3319983, 1486788.5),
                 (1106259, 1835838, 729579.0), (2796420, 3770427, 974007.1)],
        "total": (22944271.2, 36035751.5, 13091480.3)},
    2023: {
        "url": "https://gov.uz/en/imv/sections/view/73009",
        "rows": [(2843668.7, 6805966.9, 3962298.2),
                 (3931237.3, 8137280.9, 4206043.6),
                 (3876553.9, 5968448.3, 2091894.3),
                 (2227914.1, 4645672.2, 2417758.1),
                 (4607530.3, 10519288.9, 5911758.6),
                 (3039379.5, 4046066.4, 1006686.9),
                 (3516824.7, 8113551.3, 4596726.6),
                 (5100106.1, 8778506.0, 3678399.9),
                 (3043001.2, 7943996.9, 4900995.7),
                 (1390321.0, 3147650.5, 1757329.5),
                 (6024137.2, 7770286.2, 1746149.0),
                 (5169331.4, 9889887.1, 4720555.7),
                 (2740659.5, 5609996.4, 2869337.0),
                 (8218263.3, 10364069.9, 2145806.6)],
        "total": (55728928.3, 101740668.0, 46011739.7)},
}


def L(a, b, c, d, e):
    return {"uz-Latn": a, "uz-Cyrl": b, "kaa": c, "ru": d, "en": e}


REGIONAL = {
    "local_budget_revenue_regional": (
        "billion UZS, current prices, executed", "neutral",
        L("Mahalliy byudjet daromadlari ijrosi (mlrd so‘m, joriy narxlarda)",
          "Маҳаллий бюджет даромадлари ижроси (млрд сўм, жорий нархларда)",
          "Jergilikli byudjet dáramatları orınlanıwı (mlrd som, házirgi bahalarda)",
          "Исполнение доходов местного бюджета (млрд сум, текущие цены)",
          "Local budget revenue execution (billion UZS, current prices)")),
    "local_budget_expenditure_regional": (
        "billion UZS, current prices, executed", "neutral",
        L("Mahalliy byudjet xarajatlari ijrosi (mlrd so‘m, joriy narxlarda)",
          "Маҳаллий бюджет харажатлари ижроси (млрд сўм, жорий нархларда)",
          "Jergilikli byudjet qárejetleri orınlanıwı (mlrd som, házirgi bahalarda)",
          "Исполнение расходов местного бюджета (млрд сум, текущие цены)",
          "Local budget expenditure execution (billion UZS, current prices)")),
    "local_budget_transfers_regional": (
        "billion UZS, current prices, executed", "neutral",
        L("Byudjetlararo transfertlar (mlrd so‘m, joriy narxlarda)",
          "Бюджетлараро трансфертлар (млрд сўм, жорий нархларда)",
          "Byudjetler aralıq transfertler (mlrd som, házirgi bahalarda)",
          "Межбюджетные трансферты (млрд сум, текущие цены)",
          "Interbudgetary transfers (billion UZS, current prices)")),
    "local_budget_own_coverage_regional": (
        "% of expenditure, derived", "higher_better",
        L("O‘z daromadlarining xarajatlarni qoplash darajasi (%)",
          "Ўз даромадларининг харажатларни қоплаш даражаси (%)",
          "Óz dáramatlarınıń qárejetlerdi qaplaw dárejesi (%)",
          "Покрытие расходов собственными доходами (%)",
          "Own-revenue coverage of expenditure (%)")),
    "local_budget_transfer_share_regional": (
        "% of expenditure, derived", "neutral",
        L("Transfertlarning xarajatlardagi ulushi (%)",
          "Трансфертларнинг харажатлардаги улуши (%)",
          "Transfertlerdiń qárejetlerdegi úlesi (%)",
          "Доля трансфертов в расходах (%)",
          "Transfer share of expenditure (%)")),
    "local_budget_expenditure_pc_regional": (
        "thousand UZS per capita, current prices, derived", "neutral",
        L("Jon boshiga mahalliy byudjet xarajatlari (ming so‘m, joriy narxlarda)",
          "Жон бошига маҳаллий бюджет харажатлари (минг сўм, жорий нархларда)",
          "Jan basına jergilikli byudjet qárejetleri (mıń som, házirgi bahalarda)",
          "Расходы местного бюджета на душу населения (тыс. сум, текущие цены)",
          "Local budget expenditure per capita (thousand UZS, current prices)")),
}
NATIONAL = {
    "budget_education_expenditure_national": (
        4774, "billion UZS, current prices, executed (budgetary central government)",
        L("Ta’limga byudjet xarajatlari, markaziy byudjet (mlrd so‘m, joriy narxlarda)",
          "Таълимга бюджет харажатлари, марказий бюджет (млрд сўм, жорий нархларда)",
          "Bilim beriwge byudjet qárejetleri, oraylıq byudjet (mlrd som, házirgi bahalarda)",
          "Бюджетные расходы на образование, центральный бюджет (млрд сум, текущие цены)",
          "Budget expenditure on education, central government (billion UZS, current prices)")),
    "budget_health_expenditure_national": (
        4771, "billion UZS, current prices, executed (budgetary central government)",
        L("Sog‘liqni saqlashga byudjet xarajatlari, markaziy byudjet (mlrd so‘m, joriy narxlarda)",
          "Соғлиқни сақлашга бюджет харажатлари, марказий бюджет (млрд сўм, жорий нархларда)",
          "Densawlıqtı saqlawǵa byudjet qárejetleri, oraylıq byudjet (mlrd som, házirgi bahalarda)",
          "Бюджетные расходы на здравоохранение, центральный бюджет (млрд сум, текущие цены)",
          "Budget expenditure on health, central government (billion UZS, current prices)")),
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
    return get(meta["file"])[0]


def main():
    panel = list(csv.DictReader(open(ROOT / "data/SIAT_panel.csv",
                                     encoding="utf-8-sig")))
    # Regional population base from the panel (stated for per-capita).
    region_pop = {}
    for r in panel:
        if r["population"].strip():
            key = (r["soato_code"][:4], int(r["year"]))
            region_pop[key] = region_pop.get(key, 0) + float(r["population"])

    records, ctx = [], {"indicators": {}}
    latest = {iid: {} for iid in REGIONAL}
    for year, table in MEF_REGIONAL.items():
        rows = table["rows"]
        assert len(rows) == 14
        for i in range(3):
            assert abs(sum(r[i] for r in rows) - table["total"][i]) < 2, \
                (year, i, sum(r[i] for r in rows), table["total"][i])
        for code, (rev, exp, tr) in zip(REGION_CODES, rows):
            assert abs(exp - rev - tr) < 2, (year, code)
            pop = region_pop[(code, year)]
            vals = {
                "local_budget_revenue_regional": rev / 1000,
                "local_budget_expenditure_regional": exp / 1000,
                "local_budget_transfers_regional": tr / 1000,
                "local_budget_own_coverage_regional": 100 * rev / exp,
                "local_budget_transfer_share_regional": 100 * tr / exp,
                "local_budget_expenditure_pc_regional": exp * 1e6 / pop / 1000,
            }
            for iid, v in vals.items():
                records.append({
                    "indicator_id": iid, "geography_code": code,
                    "year": year, "value": round(v, 4),
                    "unit": REGIONAL[iid][0],
                    "spatial_support": "regional_context",
                    "source_url": table["url"]})
                if code not in latest[iid] or year > latest[iid][code][0]:
                    latest[iid][code] = [year, round(v, 4)]
    for iid, (unit, polarity, labels) in REGIONAL.items():
        ctx["indicators"][iid] = {
            "unit": unit, "spatial_support": "regional_context",
            "polarity": polarity, "source_dataset": "MEF gov.uz/imv",
            "latest": latest[iid]}

    # National COFOG expenditure (SIAT), sum of functional components.
    nat_latest = {}
    for iid, (did, unit, labels) in NATIONAL.items():
        data = fetch_dataset(did)
        totals = {}
        for row in data["data"]:
            for k, v in row.items():
                if len(k) == 4 and k.isdigit() and v not in (None, ""):
                    totals[int(k)] = totals.get(int(k), 0) + float(v)
        assert totals and min(totals) == 2016 and max(totals) == 2025, iid
        for year, v in sorted(totals.items()):
            records.append({
                "indicator_id": iid, "geography_code": "1700",
                "year": year, "value": round(v, 4), "unit": unit,
                "spatial_support": "national_context",
                "source_url": f"https://siat.stat.uz/data/{did}/"})
        nat_latest[iid] = [max(totals), round(totals[max(totals)], 4)]
        ctx["indicators"][iid] = {
            "unit": unit, "spatial_support": "national_context",
            "polarity": "neutral", "source_dataset": did,
            "latest": {"1700": nat_latest[iid]},
            "series": {str(y): round(v, 4) for y, v in sorted(totals.items())}}

    records.sort(key=lambda r: (r["indicator_id"], r["geography_code"],
                                r["year"]))
    with open(ROOT / "data/finance_context.csv", "w", encoding="utf-8",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)
    (ROOT / "data/finance_context.json").write_text(
        json.dumps(ctx, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    index_path = ROOT / "index.html"
    html = index_path.read_text(encoding="utf-8")
    block = "/*FINCTX_START*/const FINCTX=" + json.dumps(
        ctx, ensure_ascii=False, separators=(",", ":")) + ";/*FINCTX_END*/"
    if "/*FINCTX_START*/" in html:
        html = re.sub(r"/\*FINCTX_START\*/.*?/\*FINCTX_END\*/", block,
                      html, flags=re.S)
    else:
        html = html.replace("const HIST=", block + "\nconst HIST=", 1)
    index_path.write_text(html, encoding="utf-8")

    # Registry
    reg_path = ROOT / "data/indicator_registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    existing = {i["indicator_id"] for i in reg["indicators"]}
    entries = {}
    for iid, (unit, polarity, labels) in REGIONAL.items():
        recs = [r for r in records if r["indicator_id"] == iid]
        entries[iid] = {
            "indicator_id": iid, "theme": "public_finance", "tier": "context",
            "spatial_support": "regional_context", "unit": unit,
            "polarity": polarity, "quality_flag": "official",
            "source": "Ministry of Economy and Finance of Uzbekistan "
                      "(gov.uz/imv local-budget execution tables)",
            "source_urls": [MEF_REGIONAL[y]["url"] for y in sorted(MEF_REGIONAL)],
            "calculation": "executed annual values as published (million UZS "
                           "converted to billion); derived shares/coverage "
                           "and per-capita use SIAT panel regional population "
                           "sums, same year" if "derived" in unit else
                           "executed annual values as published, million UZS "
                           "converted to billion",
            "licence": "Official published budget execution data, reused "
                       "with attribution",
            "coverage": {"districts_with_data": 0, "districts_total": 206,
                         "observations": len(recs),
                         "years": [min(r["year"] for r in recs),
                                   max(r["year"] for r in recs)]},
            "update_frequency": "annual tables as published (sparse years)",
            "update_path": "scripts/build_public_finance.py (Phase 9.0)",
            "labels": labels, "definition": None,
            "definition_status": "pending — formal five-language "
                                 "definitions in Phase 13.1; Karakalpak "
                                 "labels pending native review",
        }
    for iid, (did, unit, labels) in NATIONAL.items():
        recs = [r for r in records if r["indicator_id"] == iid]
        entries[iid] = {
            "indicator_id": iid, "theme": "public_finance", "tier": "context",
            "spatial_support": "national_context", "unit": unit,
            "polarity": "neutral", "quality_flag": "official",
            "source": "SIAT — National Statistics Agency of Uzbekistan "
                      "(preparer: Ministry of Economy and Finance, GFSM 2014)",
            "source_urls": [f"https://siat.stat.uz/data/{did}/"],
            "calculation": f"sum of COFOG functional components in SIAT {did}; "
                           "budgetary central government actuals only, "
                           "extrabudgetary and local government excluded; "
                           "coverage breaks visible in source (2019-2020) "
                           "are flagged, not smoothed",
            "licence": "Official aggregate statistics reusable with "
                       "attribution (see docs/DATA_POLICY.md)",
            "coverage": {"districts_with_data": 0, "districts_total": 206,
                         "observations": len(recs),
                         "years": [min(r["year"] for r in recs),
                                   max(r["year"] for r in recs)]},
            "update_frequency": "annual (SIAT publication cycle)",
            "update_path": "scripts/build_public_finance.py (Phase 9.0)",
            "labels": labels, "definition": None,
            "definition_status": "pending — formal five-language "
                                 "definitions in Phase 13.1; Karakalpak "
                                 "labels pending native review",
        }
    for iid, entry in entries.items():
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
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=1),
                        encoding="utf-8")

    # SIAT catalogue finance search (inventory evidence).
    catalogue = get("https://api.siat.stat.uz/sdmx/")
    leaves = []

    def walk(node, path=""):
        p = f"{path} > {node['name_en']}" if path else node["name_en"]
        if not node.get("children"):
            leaves.append((node, p))
        for child in node.get("children") or []:
            walk(child, p)

    for section in catalogue["results"]:
        walk(section)
    budget_named = [(n, p) for n, p in leaves
                    if re.search(r"\bbudget\b", n["name_en"], re.I)]

    lines = [
        "# Public finance inventory (Phase 9.0)", "",
        "Generated by `scripts/build_public_finance.py`. Sources checked",
        "2026-12-23. Execution, approved allocations and forecasts are",
        "kept distinct throughout; everything published is execution.",
        "",
        "## Headline finding: no admitted district budget series", "",
        "No freely accessible structured source publishes district-level",
        "budget revenue/expenditure execution for all 206 districts:",
        "",
        f"- **SIAT** has no finance section. Its catalogue ({len(leaves)} leaf",
        f"  datasets) contains {len(budget_named)} budget-named datasets, all",
        "  national: COFOG expenditure by function (4774 education, 4771",
        "  health) plus budget-financed fixed-capital investment",
        "  (1334/2622/2636/2657/2646/3785, geography-verified national/",
        "  by-activity). 4774/4771 are budgetary central government",
        "  actuals 2016-2025,",
        "  preparer Ministry of Economy and Finance, GFSM 2014). No",
        "  district or regional budget dataset exists in SIAT.",
        "- **OpenBudget (openbudget.uz)** publishes state/local budget",
        "  execution and budget-organisation expenditure, and is the",
        "  natural district source, but automated access is blocked",
        "  (HTTP 403 from this environment) and no documented public",
        "  API or bulk download was found. Next step: Sobir-side check",
        "  in a browser / ministry data request for an export or API;",
        "  participatory-budgeting projects are Phase 9.1, not 9.0.",
        "- **data.egov.uz** (CC BY-SA portal) carries scattered regional",
        "  hokimiyat budget-parameter datasets (e.g. olddata.gov.uz",
        "  dataset 3786, Namangan region districts, 2017, stale) — not a",
        "  maintained all-district panel; catalogued, not published.",
        "- **Kengash decisions** (regulation.gov.uz, e-qaror) publish each",
        "  district's approved budget parameters and quarterly execution",
        "  reports as individual documents. Approved plans are not",
        "  execution, and assembling 206 districts x years from PDFs",
        "  would mix plans, revised plans and quarterly actuals;",
        "  catalogued as the document layer, not a panel.",
        "",
        "## Published (admission test passed)", "",
        "Regional context (`data/finance_context.csv`, Region sector):",
        "local-budget executed revenue, expenditure and interbudgetary",
        "transfers by region for 2018 and 2023 — the annual tables the",
        "Ministry of Economy and Finance publishes on gov.uz/imv",
        "(sparse years as published, no interpolation; quarterly columns",
        "in the same tables are not published here). Derived: own-revenue",
        "coverage and transfer share of expenditure, and expenditure per",
        "capita using SIAT panel district populations summed to region",
        "(same year, stated base). Nominal, current prices, labelled.",
        "Transcription verified: regional rows sum to the published",
        "totals and transfer = expenditure - revenue for every region.",
        "",
        "National context (Overview): budgetary central government",
        "actual expenditure on education (SIAT 4774) and health (4771),",
        "2016-2025, sum of COFOG components, nominal. Extrabudgetary and",
        "local-government expenditure are excluded by the source, so",
        "these are not total public spending on education/health;",
        "coverage breaks in the source (2019-2020 jumps) are flagged in",
        "the registry calculation note, not smoothed.",
        "",
        "| Indicator | Source | Geography | Years | Unit |",
        "|---|---|---|---|---|",
    ]
    for iid, (unit, polarity, labels) in REGIONAL.items():
        lines.append(f"| {iid} | MEF gov.uz/imv | regional | 2018, 2023 "
                     f"| {unit} |")
    for iid, (did, unit, labels) in NATIONAL.items():
        lines.append(f"| {iid} | [SIAT {did}](https://siat.stat.uz/data/{did}/) "
                     f"| national | 2016-2025 | {unit} |")
    lines += [
        "",
        "## Budget-named SIAT datasets (all national)", "",
        "| SIAT dataset | Period | Name |", "|---|---|---|",
    ]
    for n, p in sorted(budget_named, key=lambda x: x[0]["code"]):
        lines.append(f"| [{n['id']}](https://siat.stat.uz/data/{n['id']}/) "
                     f"| {n.get('period') or ''} | {n['name_en']} |")
    lines.append("")
    (ROOT / "docs/PUBLIC_FINANCE_INVENTORY.md").write_text(
        "\n".join(lines), encoding="utf-8")
    print(f"SIAT leaves {len(leaves)} budget-named {len(budget_named)}")
    print("finance records", len(records))
    for iid in list(REGIONAL) + list(NATIONAL):
        recs = [r for r in records if r["indicator_id"] == iid]
        print(iid, len(recs), min(r["year"] for r in recs),
              max(r["year"] for r in recs))


if __name__ == "__main__":
    main()
