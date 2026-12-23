"""Phase 9.1: Open Budget (participatory budgeting) integration.

Access finding (checked 2026-12-23): openbudget.uz blocks automated
access from this environment (robots.txt HTTP 403; homepage redirects
to a bot-check), and no documented public API, bulk download or
data.egov.uz dataset for participatory-budgeting projects was found.
Nothing was scraped, no access control bypassed, no undocumented or
authenticated endpoint used. District/mahalla project-level data
therefore stays a documented gap (see docs/OPEN_BUDGET_INVENTORY.md
for the exact Sobir-side next steps and a draft MEF data request).

Published instead, at honest geography, from a CC BY academic
compilation of the portal's own season statistics (Murtozaeva 2026,
American Journal of Social and Humanitarian Research 7(10), 94-102,
Tables 2-3; source stated there as openbudget.uz / MEF), cross-checked
against official reporting where available (2026 season 1: 2,192
winning projects and ~3.2 trillion UZS in parliamentary budget-
execution reporting, matching the compilation's regional total of
3,274.2 billion UZS):

- national_context, by season 2023-1 .. 2025-2: proposals submitted,
  proposals rejected at moderation, winning projects, funds formed
  for the season (billion UZS, current prices), winning projects'
  total value (billion UZS, current prices; an allocation, NOT
  execution), and fund utilisation (winning value / funds formed).
  Votes by season are not in the compilation and are not published;
  proposals, winners, allocations and execution stay distinct.
- regional_context, 2026 season 1: funds allocated by region
  (billion UZS, current prices) and per capita (UZS; population base
  as stated in the source). Regional values are never district values.

2024 season 2 utilisation exceeds 100% in the source (winning value
2,330.5 > funds formed 2,271.7 billion UZS), consistent with
supplementary allocations during the season; flagged, not smoothed.

Run from repository root: python3 scripts/build_open_budget.py
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_URL = ("https://www.globalresearchnetwork.us/index.php/ajshr/"
              "article/download/5720/5129")
REGION_CODES = ["1735", "1703", "1706", "1708", "1710", "1712", "1714",
                "1718", "1722", "1724", "1727", "1730", "1733", "1726"]
# (period, submitted, rejected, winners, funds formed bln, winning bln)
SEASONS = [
    ("2023-1", 55970, 22289, 2985, 2882.9, 2788.3),
    ("2023-2", 49464, 15975, 1192, 1424.4, 1319.2),
    ("2024-1", 35575, 6560, 2824, 3373.3, 3259.0),
    ("2024-2", 27474, 4228, 1950, 2271.7, 2330.5),
    ("2025-1", 28399, 4942, 2419, 3359.8, 2991.7),
    ("2025-2", 22263, 3529, 2367, 3337.8, 3292.4),
]
# 2026 season 1 by region, REGION_CODES order: (funds bln UZS, UZS/capita)
REGIONAL_2026_1 = [
    (205.8, 100829), (290.1, 83181), (174.2, 83382), (119.9, 77246),
    (280.0, 76225), (119.8, 108621), (267.8, 84797), (365.0, 84195),
    (223.3, 75082), (112.6, 120031), (358.8, 114494), (353.0, 84419),
    (171.7, 83910), (232.1, 73801),
]


def L(a, b, c, d, e):
    return {"uz-Latn": a, "uz-Cyrl": b, "kaa": c, "ru": d, "en": e}


NATIONAL = {
    "openbudget_proposals_national": ("proposals per season", L(
        "Tashabbusli byudjet: kiritilgan takliflar (mavsum)",
        "Ташаббусли бюджет: киритилган таклифлар (мавсум)",
        "Baslama byudjeti: kirgizilgen usınıslar (máwsim)",
        "Инициативный бюджет: поданные предложения (сезон)",
        "Participatory budget: proposals submitted (season)")),
    "openbudget_rejected_national": ("proposals per season", L(
        "Tashabbusli byudjet: rad etilgan takliflar (mavsum)",
        "Ташаббусли бюджет: рад этилган таклифлар (мавсум)",
        "Baslama byudjeti: biykar etilgen usınıslar (máwsim)",
        "Инициативный бюджет: отклонённые предложения (сезон)",
        "Participatory budget: proposals rejected (season)")),
    "openbudget_winners_national": ("projects per season", L(
        "Tashabbusli byudjet: g‘olib loyihalar (mavsum)",
        "Ташаббусли бюджет: ғолиб лойиҳалар (мавсум)",
        "Baslama byudjeti: jeńimpaz joybarlar (máwsim)",
        "Инициативный бюджет: проекты-победители (сезон)",
        "Participatory budget: winning projects (season)")),
    "openbudget_funds_formed_national": (
        "billion UZS, current prices, per season", L(
            "Tashabbusli byudjet: shakllangan mablag‘ (mlrd so‘m, joriy narxlarda, mavsum)",
            "Ташаббусли бюджет: шаклланган маблағ (млрд сўм, жорий нархларда, мавсум)",
            "Baslama byudjeti: qáliplesken qarjı (mlrd som, házirgi bahalarda, máwsim)",
            "Инициативный бюджет: сформированные средства (млрд сум, текущие цены, сезон)",
            "Participatory budget: funds formed (billion UZS, current prices, season)")),
    "openbudget_winning_value_national": (
        "billion UZS, current prices, allocated not executed, per season", L(
            "Tashabbusli byudjet: g‘olib loyihalar qiymati (mlrd so‘m, joriy narxlarda, ajratilgan — ijro emas)",
            "Ташаббусли бюджет: ғолиб лойиҳалар қиймати (млрд сўм, жорий нархларда, ажратилган — ижро эмас)",
            "Baslama byudjeti: jeńimpaz joybarlar qunı (mlrd som, házirgi bahalarda, ajıratılǵan — orınlanıw emes)",
            "Инициативный бюджет: стоимость проектов-победителей (млрд сум, текущие цены, выделено — не исполнение)",
            "Participatory budget: winning projects' value (billion UZS, current prices, allocated — not execution)")),
    "openbudget_fund_utilisation_national": ("% of funds formed, derived", L(
        "Tashabbusli byudjet: mablag‘dan foydalanish darajasi (%)",
        "Ташаббусли бюджет: маблағдан фойдаланиш даражаси (%)",
        "Baslama byudjeti: qarjıdan paydalanıw dárejesi (%)",
        "Инициативный бюджет: уровень использования средств (%)",
        "Participatory budget: fund utilisation (%)")),
}
REGIONAL = {
    "openbudget_funds_regional": (
        "billion UZS, current prices, allocated, 2026 season 1", L(
            "Tashabbusli byudjet mablag‘i, hudud (mlrd so‘m, joriy narxlarda, 2026-yil 1-mavsum)",
            "Ташаббусли бюджет маблағи, ҳудуд (млрд сўм, жорий нархларда, 2026-йил 1-мавсум)",
            "Baslama byudjeti qarjısı, aymaq (mlrd som, házirgi bahalarda, 2026-jıl 1-máwsim)",
            "Средства инициативного бюджета, регион (млрд сум, текущие цены, 1-й сезон 2026)",
            "Participatory budget funds, region (billion UZS, current prices, 2026 season 1)")),
    "openbudget_funds_pc_regional": (
        "UZS per capita, current prices, allocated, 2026 season 1", L(
            "Tashabbusli byudjet mablag‘i jon boshiga, hudud (so‘m, joriy narxlarda, 2026-yil 1-mavsum)",
            "Ташаббусли бюджет маблағи жон бошига, ҳудуд (сўм, жорий нархларда, 2026-йил 1-мавсум)",
            "Baslama byudjeti qarjısı jan basına, aymaq (som, házirgi bahalarda, 2026-jıl 1-máwsim)",
            "Средства инициативного бюджета на душу населения, регион (сум, текущие цены, 1-й сезон 2026)",
            "Participatory budget funds per capita, region (UZS, current prices, 2026 season 1)")),
}

UI_STRINGS = [
    ["Tashabbusli byudjet (milliy kontekst, mavsumlar)",
     "Tashabbusli byudjet (milliy kontekst, mavsumlar)",
     "Ташаббусли бюджет (миллий контекст, мавсумлар)",
     "Participatory budget (national context, by season)",
     "Инициативный бюджет (национальный контекст, по сезонам)",
     "Baslama byudjeti (milliy kontekst, máwsimler)"],
    ["Tashabbusli byudjet (hududiy kontekst)",
     "Tashabbusli byudjet (hududiy kontekst)",
     "Ташаббусли бюджет (ҳудудий контекст)",
     "Participatory budget (regional context)",
     "Инициативный бюджет (региональный контекст)",
     "Baslama byudjeti (aymaqlıq kontekst)"],
    ["Ochiq byudjet portali statistikasi (ilmiy jamlanma orqali); takliflar, g‘oliblar va ajratilgan mablag‘ alohida — g‘olib qiymati ijro emas, nominal. Mavsumlar bo‘yicha ovozlar ochiq jamlanmada yo‘q; tuman/mahalla loyihalari e’lon qilinmagan.",
     "Ochiq byudjet portali statistikasi (ilmiy jamlanma orqali); takliflar, g‘oliblar va ajratilgan mablag‘ alohida — g‘olib qiymati ijro emas, nominal. Mavsumlar bo‘yicha ovozlar ochiq jamlanmada yo‘q; tuman/mahalla loyihalari e’lon qilinmagan.",
     "Очиқ бюджет портали статистикаси (илмий жамланма орқали); таклифлар, ғолиблар ва ажратилган маблағ алоҳида — ғолиб қиймати ижро эмас, номинал. Мавсумлар бўйича овозлар очиқ жамланмада йўқ; туман/маҳалла лойиҳалари эълон қилинмаган.",
     "Open Budget portal statistics (via a scholarly compilation); proposals, winners and allocated funds are distinct — winning value is an allocation, not execution, nominal. Votes by season are not in the open compilation; district/mahalla projects are not published.",
     "Статистика портала «Открытый бюджет» (через научную компиляцию); предложения, победители и выделенные средства различны — стоимость победителей это выделение, а не исполнение, номинально. Голосов по сезонам в открытой компиляции нет; проекты районов/махаллей не публикуются.",
     "Ashıq byudjet portalı statistikası (ilimiy jıynaq arqalı); usınıslar, jeńimpazlar hám ajıratılǵan qarjı bólek — jeńimpaz qunı orınlanıw emes, nominal. Máwsimler boyınsha dawıslar ashıq jıynaqta joq; rayon/máhálle joybarları járiyalanbaǵan."],
    ["2026-yil 1-mavsum, hudud darajasi; hududiy qiymat tuman qiymati emas. Ajratilgan mablag‘, ijro emas, nominal.",
     "2026-yil 1-mavsum, hudud darajasi; hududiy qiymat tuman qiymati emas. Ajratilgan mablag‘, ijro emas, nominal.",
     "2026-йил 1-мавсум, ҳудуд даражаси; ҳудудий қиймат туман қиймати эмас. Ажратилган маблағ, ижро эмас, номинал.",
     "2026 season 1, region level; a regional value is not a district value. Allocated funds, not execution, nominal.",
     "1-й сезон 2026 года, уровень региона; региональное значение не является районным. Выделенные средства, а не исполнение, номинально.",
     "2026-jıl 1-máwsim, aymaq dárejesi; aymaqlıq mánis rayon mánisi emes. Ajıratılǵan qarjı, orınlanıw emes, nominal."],
]


def main():
    # Transcription checks against the source's own annual totals.
    assert sum(s[4] for s in SEASONS if s[0].startswith("2023")) == 4307.3
    assert abs(sum(s[4] for s in SEASONS if s[0].startswith("2024"))
               - 5645.0) < 0.05
    assert abs(sum(s[4] for s in SEASONS if s[0].startswith("2025"))
               - 6697.6) < 0.05
    # Regional rows sum to 3274.1 vs published total 3274.2 (rounding).
    assert abs(sum(r[0] for r in REGIONAL_2026_1) - 3274.2) < 0.15
    for period, total, rejected, winners, formed, winning in SEASONS:
        assert 0 < rejected < total and 0 < winners < total, period

    records, ctx = [], {"indicators": {}}
    nat_values = {iid: {} for iid in NATIONAL}
    for period, total, rejected, winners, formed, winning in SEASONS:
        vals = {
            "openbudget_proposals_national": total,
            "openbudget_rejected_national": rejected,
            "openbudget_winners_national": winners,
            "openbudget_funds_formed_national": formed,
            "openbudget_winning_value_national": winning,
            "openbudget_fund_utilisation_national":
                round(100 * winning / formed, 2),
        }
        for iid, v in vals.items():
            nat_values[iid][period] = v
            records.append({
                "indicator_id": iid, "geography_code": "1700",
                "period": period, "value": v,
                "unit": NATIONAL[iid][0],
                "spatial_support": "national_context",
                "source_url": SOURCE_URL})
    for iid, (unit, labels) in NATIONAL.items():
        latest_period = SEASONS[-1][0]
        ctx["indicators"][iid] = {
            "unit": unit, "spatial_support": "national_context",
            "polarity": "neutral",
            "source_dataset": "Open Budget portal via Murtozaeva 2026",
            "latest": {"1700": [latest_period,
                                nat_values[iid][latest_period]]},
            "series": nat_values[iid]}

    reg_latest = {iid: {} for iid in REGIONAL}
    for code, (funds, pc) in zip(REGION_CODES, REGIONAL_2026_1):
        for iid, v in (("openbudget_funds_regional", funds),
                       ("openbudget_funds_pc_regional", pc)):
            records.append({
                "indicator_id": iid, "geography_code": code,
                "period": "2026-1", "value": v,
                "unit": REGIONAL[iid][0],
                "spatial_support": "regional_context",
                "source_url": SOURCE_URL})
            reg_latest[iid][code] = ["2026-1", v]
    for iid, (unit, labels) in REGIONAL.items():
        ctx["indicators"][iid] = {
            "unit": unit, "spatial_support": "regional_context",
            "polarity": "neutral",
            "source_dataset": "Open Budget portal via Murtozaeva 2026",
            "latest": reg_latest[iid]}

    records.sort(key=lambda r: (r["indicator_id"], r["geography_code"],
                                r["period"]))
    with open(ROOT / "data/openbudget_context.csv", "w", encoding="utf-8",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)
    (ROOT / "data/openbudget_context.json").write_text(
        json.dumps(ctx, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    # --- index.html: embed + tables + draw function (idempotent) ---
    index_path = ROOT / "index.html"
    html = index_path.read_text(encoding="utf-8")
    block = "/*OBCTX_START*/const OBCTX=" + json.dumps(
        ctx, ensure_ascii=False, separators=(",", ":")) + ";/*OBCTX_END*/"
    if "/*OBCTX_START*/" in html:
        html = re.sub(r"/\*OBCTX_START\*/.*?/\*OBCTX_END\*/", block,
                      html, flags=re.S)
    else:
        html = html.replace("const HIST=", block + "\nconst HIST=", 1)

    nat_labels = {iid: NATIONAL[iid][1]["uz-Latn"] for iid in NATIONAL}
    reg_labels = {iid: REGIONAL[iid][1]["uz-Latn"] for iid in REGIONAL}
    draw = (
        'function drawOpenBudget(){if(typeof OBCTX==="undefined")return;'
        'let fmt2=window.OT?{format:v=>window.OT.format(v)}:'
        'new Intl.NumberFormat("uz-Latn-UZ",{maximumFractionDigits:2});'
        'let fill=(id,labels,key)=>{let tb=$(id);if(!tb)return;'
        'tb.replaceChildren();for(let [k,label] of Object.entries(labels))'
        '{let cell=OBCTX.indicators[k]?.latest[key],'
        'tr=document.createElement("tr");'
        'for(let t of [label,cell?cell[0]:"—",'
        'cell?fmt2.format(cell[1]):"—"])'
        '{let td=document.createElement("td");td.textContent=t;tr.append(td)}'
        'tb.append(tr)}};'
        f'fill("obnatstats",{json.dumps(nat_labels, ensure_ascii=False)},"1700");'
        f'fill("obregstats",{json.dumps(reg_labels, ensure_ascii=False)},'
        '$("district").value.slice(0,4))}\n')
    if "function drawOpenBudget" in html:
        html = re.sub(r"function drawOpenBudget\(\).*?\n(?=function \w)",
                      draw, html, flags=re.S)
    else:
        html = html.replace("function render(){", draw + "function render(){", 1)
    if "drawOpenBudget();" not in html:
        html = html.replace("drawFinContext();",
                            "drawFinContext();drawOpenBudget();", 1)

    nat_table = (
        '<h3 style="text-align:center" data-i18n="Tashabbusli byudjet '
        '(milliy kontekst, mavsumlar)">Tashabbusli byudjet (milliy '
        'kontekst, mavsumlar)</h3><table><thead><tr><th>Ko‘rsatkich</th>'
        '<th>Yil</th><th data-i18n="Qiymat">Qiymat</th></tr></thead>'
        '<tbody id="obnatstats"></tbody></table>'
        f'<p id="obnatnote" style="text-align:center" '
        f'data-i18n="{UI_STRINGS[2][0]}">{UI_STRINGS[2][0]}</p>')
    if 'id="obnatstats"' not in html:
        anchor = '<p id="finnatnote"'
        i = html.index(anchor)
        j = html.index("</p>", i) + len("</p>")
        html = html[:j] + nat_table + html[j:]
    reg_table = (
        '<h3 style="text-align:center" data-i18n="Tashabbusli byudjet '
        '(hududiy kontekst)">Tashabbusli byudjet (hududiy kontekst)</h3>'
        '<table><thead><tr><th>Ko‘rsatkich</th><th>Yil</th>'
        '<th data-i18n="Qiymat">Qiymat</th></tr></thead>'
        '<tbody id="obregstats"></tbody></table>'
        f'<p id="obregnote" style="text-align:center" '
        f'data-i18n="{UI_STRINGS[3][0]}">{UI_STRINGS[3][0]}</p>')
    if 'id="obregstats"' not in html:
        anchor = '<p id="finregnote"'
        i = html.index(anchor)
        j = html.index("</p>", i) + len("</p>")
        html = html[:j] + reg_table + html[j:]
    index_path.write_text(html, encoding="utf-8")

    # --- language.js rows (idempotent) ---
    lang_path = ROOT / "language.js"
    lang = lang_path.read_text(encoding="utf-8")
    new_rows = []
    all_strings = UI_STRINGS + [
        [labels["uz-Latn"], labels["uz-Latn"], labels["uz-Cyrl"],
         labels["en"], labels["ru"], labels["kaa"]]
        for unit, labels in list(NATIONAL.values()) + list(REGIONAL.values())]
    for row in all_strings:
        if json.dumps(row[0], ensure_ascii=False) not in lang:
            new_rows.append(json.dumps(row, ensure_ascii=False) + ",")
    if new_rows:
        lang = lang.replace("rows=[\n", "rows=[\n" + "\n".join(new_rows)
                            + "\n", 1)
        lang_path.write_text(lang, encoding="utf-8")

    # --- registry ---
    reg_path = ROOT / "data/indicator_registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    existing = {i["indicator_id"] for i in reg["indicators"]}
    entries = {}
    for group, support in ((NATIONAL, "national_context"),
                           (REGIONAL, "regional_context")):
        for iid, (unit, labels) in group.items():
            recs = [r for r in records if r["indicator_id"] == iid]
            years = sorted({int(r["period"][:4]) for r in recs})
            entries[iid] = {
                "indicator_id": iid, "theme": "public_finance",
                "tier": "context", "spatial_support": support,
                "unit": unit, "polarity": "neutral",
                "quality_flag": "secondary",
                "source": "Open Budget (openbudget.uz) portal season "
                          "statistics via Murtozaeva (2026), American "
                          "Journal of Social and Humanitarian Research "
                          "7(10), 94-102, Tables 2-3 (CC BY); portal "
                          "blocks automated access, no documented API",
                "source_urls": [SOURCE_URL, "https://openbudget.uz/"],
                "calculation": "as compiled in the source from portal "
                               "statistics; proposals, rejected, "
                               "winners, funds formed and winning "
                               "value (allocation, not execution) "
                               "kept distinct; utilisation derived "
                               "as winning value / funds formed; "
                               "2024-2 exceeds 100% in source "
                               "(supplementary allocations), flagged "
                               "not smoothed; votes by season not in "
                               "the compilation and not published",
                "licence": "CC BY 4.0 (compilation); underlying portal "
                           "statistics official, reused with attribution",
                "coverage": {"districts_with_data": 0,
                             "districts_total": 206,
                             "observations": len(recs),
                             "years": [years[0], years[-1]]},
                "update_frequency": "per season as compiled",
                "update_path": "scripts/build_open_budget.py (Phase 9.1); "
                               "district/project level pending portal "
                               "export or MEF data request",
                "labels": labels, "definition": None,
                "definition_status": "pending — formal five-language "
                                     "definitions in Phase 13.1; "
                                     "Karakalpak labels pending "
                                     "native review",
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
    print("openbudget records", len(records),
          "indicators", len(ctx["indicators"]),
          "registry total", len(reg["indicators"]))


if __name__ == "__main__":
    main()
