"""Phase 8.3: inventory SIAT social statistics and publish admitted
social-infrastructure indicators.

Geography-verifies every annual (period "Yillik") leaf dataset in SIAT
section 2 subsections Social sphere and Population Living standards
(873 datasets at last run; Demography/Labor market were covered by the
core panel and Phase 8.0), plus the Phase 7.1 housing-stock district
series from section 3 and commissioned schools/hospitals/networks from
section 1. Writes docs/SIAT_SOCIAL_INVENTORY.md and publishes only
indicators passing the admission test (docs/ROADMAP.md):

- district_measured (columns in data/SIAT_panel.csv +
  data/SIAT_dictionary.csv): derived general-education pupils (sum of
  SIAT age breakdowns 2898-2909), hospitals/doctors/beds, vaccination,
  infectious-disease incidence, housing stock and room composition,
  commissioned school places/hospital beds/polyclinic capacity and
  water/gas networks. Schools, teachers and preschool exist only at
  regional level in SIAT and are regional context, never copied into
  districts.
- regional_context (data/social_context.csv/.json, embedded in
  index.html): preschool coverage/organisations, schools, teachers,
  libraries, parks, pensioners, average pension (nominal, labelled),
  poverty, income per capita (nominal) and real income growth,
  registered crimes.

Placeholder traps: a year in which every district value is zero is a
placeholder year and is dropped whole (pupils 2025, vaccination 2023,
disease incidence 2024, housing-stock totals 2019-2025 — those totals
are therefore published 2010-2018 only and labelled discontinued).
A zero for a district that did not yet exist that year becomes missing;
other zeros are kept as measured (e.g. no measles cases, no commissioned
beds that year). Nominal series are labelled current prices.

Run from repository root: python3 scripts/build_siat_social.py
The inventory fetch takes several minutes (873 datasets).
"""
import csv
import json
import re
import time
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Ochiq Tuman research/1.0"}
REGION_CODES = {"1735", "1703", "1706", "1708", "1710", "1712", "1714",
                "1718", "1722", "1724", "1727", "1730", "1733", "1726"}
PUPIL_COMPONENTS = list(range(2898, 2910))  # pupils by single age 7..18+
# District-geography datasets excluded after admission review.
EXCLUDED = {
    2893: "duplicate of 2909 (pupils aged 18+)",
    2880: "girls-by-age breakdown; total published as derived pupils_total, "
          "age/sex breakdowns catalogued (2880-2894)",
    3198: "housing area per capita: zero placeholders from 2019, discontinued "
          "(Phase 7.1 finding)",
    1362: "outpatient clinics already published as outpatient in the core panel",
    2631: "drinking-water provision already published as water_share",
}

# (uz, cy, kaa, ru, en)
def L(a,b,c,d,e): return {"uz-Latn":a,"uz-Cyrl":b,"kaa":c,"ru":d,"en":e}
DISTRICT={
"pupils_total":("derived","people","neutral","education",L("Umumta’lim o‘quvchilari (7–18+ yosh, yig‘indi)","Умумтаълим ўқувчилари (7–18+ ёш, йиғинди)","Ulıwma bilim beriw oqıwshıları (7–18+ jas, jıyındı)","Учащиеся общеобразовательных учреждений (7–18+ лет, сумма)","General-education pupils (ages 7–18+, sum)")),
"hospitals":(1418,"units","higher_better","health",L("Shifoxonalar soni","Шифохоналар сони","Emlewxanalar sanı","Число больниц","Number of hospitals")),
"doctors_count":(2846,"people","higher_better","health",L("Shifokorlar soni","Шифокорлар сони","Shıpakerler sanı","Число врачей","Number of doctors")),
"hospital_beds":(1432,"thousand units","higher_better","health",L("Shifoxona o‘rinlari (ming)","Шифохона ўринлари (минг)","Emlewxana orınları (mıń)","Больничные койки (тыс.)","Hospital beds (thousand)")),
"vaccination_tetanus":(1346,"% of children under 1","higher_better","health",L("1 yoshgacha bolalarni qoqsholga qarshi emlash (%)","1 ёшгача болаларни қоқшолга қарши эмлаш (%)","1 jasqa shekem balalardı qaqshalǵa qarsı emlew (%)","Вакцинация детей до 1 года против столбняка (%)","Vaccination of children under 1 against tetanus (%)")),
"vaccination_measles":(2856,"% of children under 1","higher_better","health",L("1 yoshgacha bolalarni qizamiqqa qarshi emlash (%)","1 ёшгача болаларни қизамиққа қарши эмлаш (%)","1 jasqa shekem balalardı qızamıqqa qarsı emlew (%)","Вакцинация детей до 1 года против кори (%)","Vaccination of children under 1 against measles (%)")),
"incidence_acute_intestinal":(758,"per 100,000 population","higher_worse","health",L("O‘tkir ichak infeksiyalari (100 000 kishiga)","Ўткир ичак инфекциялари (100 000 кишига)","Ótkir ishek infekciyaları (100 000 kisige)","Острые кишечные инфекции (на 100 000 населения)","Acute intestinal infections (per 100,000 population)")),
"incidence_viral_hepatitis":(1878,"per 100,000 population","higher_worse","health",L("Virusli gepatit (100 000 kishiga)","Вирусли гепатит (100 000 кишига)","Viruslı gepatit (100 000 kisige)","Вирусный гепатит (на 100 000 населения)","Viral hepatitis (per 100,000 population)")),
"incidence_measles":(1948,"per 100,000 population","higher_worse","health",L("Qizamiq (100 000 kishiga)","Қизамиқ (100 000 кишига)","Qızamıq (100 000 kisige)","Корь (на 100 000 населения)","Measles (per 100,000 population)")),
"incidence_brucellosis":(1370,"per 100,000 population","higher_worse","health",L("Brutsellyoz (100 000 kishiga)","Бруцеллёз (100 000 кишига)","Brucelloz (100 000 kisige)","Бруцеллёз (на 100 000 населения)","Brucellosis (per 100,000 population)")),
"housing_stock_area":(1244,"sq m, at year end","higher_better","housing",L("Uy-joy fondi umumiy maydoni (m², yil oxiriga)","Уй-жой фонди умумий майдони (м², йил охирига)","Úy-jay fondı ulıwma maydanı (m², jıl aqırına)","Общая площадь жилищного фонда (м², на конец года)","Total housing-stock area (sq m, at year end)")),
"dwellings_total":(1245,"units, at year end","higher_better","housing",L("Turar joylar soni (yil oxiriga)","Турар жойлар сони (йил охирига)","Turar jaylar sanı (jıl aqırına)","Число жилых помещений (на конец года)","Number of dwellings (at year end)")),
"dwellings_apartment_buildings":(2629,"units, at year end","neutral","housing",L("Ko‘p qavatli uylardagi kvartiralar","Кўп қаватли уйлардаги квартиралар","Kóp qabatlı úylerdegi kvartiralar","Квартиры в многоквартирных домах","Apartments in apartment buildings")),
"dwellings_individual_houses":(2630,"units, at year end","neutral","housing",L("Yakka tartibdagi uylar","Якка тартибдаги уйлар","Jeke tártiptegi úyler","Индивидуальные дома","Individual houses")),
"dwellings_1_room":(1247,"units, at year end","neutral","housing",L("1 xonali turar joylar","1 хонали турар жойлар","1 bólmeli turar jaylar","1-комнатные жилые помещения","1-room dwellings")),
"dwellings_2_rooms":(1248,"units, at year end","neutral","housing",L("2 xonali turar joylar","2 хонали турар жойлар","2 bólmeli turar jaylar","2-комнатные жилые помещения","2-room dwellings")),
"dwellings_3_rooms":(1249,"units, at year end","neutral","housing",L("3 xonali turar joylar","3 хонали турар жойлар","3 bólmeli turar jaylar","3-комнатные жилые помещения","3-room dwellings")),
"dwellings_4_rooms":(1250,"units, at year end","neutral","housing",L("4 xonali turar joylar","4 хонали турар жойлар","4 bólmeli turar jaylar","4-комнатные жилые помещения","4-room dwellings")),
"dwellings_5_rooms":(1251,"units, at year end","neutral","housing",L("5 xonali turar joylar","5 хонали турар жойлар","5 bólmeli turar jaylar","5-комнатные жилые помещения","5-room dwellings")),
"dwellings_6plus_rooms":(1252,"units, at year end","neutral","housing",L("6 va undan ko‘p xonali turar joylar","6 ва ундан кўп хонали турар жойлар","6 hám onnan kóp bólmeli turar jaylar","6- и более комнатные жилые помещения","6+-room dwellings")),
"commissioned_school_places":(1907,"thousand pupil places per year","higher_better","education",L("Foydalanishga topshirilgan maktab o‘rinlari (ming)","Фойдаланишга топширилган мактаб ўринлари (минг)","Paydalanıwǵa tapsırılǵan mektep orınları (mıń)","Введённые ученические места в школах (тыс.)","Commissioned school pupil places (thousand)")),
"commissioned_hospital_beds":(1910,"beds per year","higher_better","health",L("Foydalanishga topshirilgan shifoxona o‘rinlari","Фойдаланишга топширилган шифохона ўринлари","Paydalanıwǵa tapsırılǵan emlewxana orınları","Введённые больничные койки","Commissioned hospital beds")),
"commissioned_polyclinic_visits":(1913,"visits per shift per year","higher_better","health",L("Foydalanishga topshirilgan poliklinika quvvati (smenaga tashrif)","Фойдаланишга топширилган поликлиника қуввати (сменага ташриф)","Paydalanıwǵa tapsırılǵan poliklinika quwatı (smenaǵa keliw)","Введённая мощность поликлиник (посещений в смену)","Commissioned polyclinic capacity (visits per shift)")),
"commissioned_water_networks":(1954,"km per year","higher_better","housing",L("Foydalanishga topshirilgan suv tarmoqlari (km)","Фойдаланишга топширилган сув тармоқлари (км)","Paydalanıwǵa tapsırılǵan suw tarmaqları (km)","Введённые водопроводные сети (км)","Commissioned water-supply networks (km)")),
"commissioned_gas_networks":(1957,"km per year","higher_better","housing",L("Foydalanishga topshirilgan gaz tarmoqlari (km)","Фойдаланишга топширилган газ тармоқлари (км)","Paydalanıwǵa tapsırılǵan gaz tarmaqları (km)","Введённые газовые сети (км)","Commissioned gas networks (km)")),
}
REGIONAL={
"preschool_coverage_regional":(767,"% of children aged 3–6, at year end","higher_better","education",L("Maktabgacha qamrov, 3–6 yosh (%)","Мактабгача қамров, 3–6 ёш (%)","Mektepke shekem qamraw, 3–6 jas (%)","Охват дошкольным образованием, 3–6 лет (%)","Preschool coverage, ages 3–6 (%)")),
"preschool_orgs_regional":(1409,"units","higher_better","education",L("Maktabgacha ta’lim tashkilotlari","Мактабгача таълим ташкилотлари","Mektepke shekem bilim beriw shólkemleri","Дошкольные образовательные организации","Preschool education organisations")),
"schools_regional":(829,"units","higher_better","education",L("Umumta’lim muassasalari","Умумтаълим муассасалари","Ulıwma bilim beriw mákemeleri","Общеобразовательные учреждения","General-education institutions")),
"teachers_regional":(724,"people","higher_better","education",L("Umumta’lim o‘qituvchilari","Умумтаълим ўқитувчилари","Ulıwma bilim beriw oqıtıwshıları","Учителя общеобразовательных учреждений","General-education teachers")),
"libraries_regional":(3173,"units","higher_better","social",L("Kutubxonalar va axborot markazlari","Кутубхоналар ва ахборот марказлари","Kitapxanalar hám málimleme orayları","Библиотеки и информационные центры","Libraries and information centres")),
"parks_regional":(3955,"units","higher_better","social",L("Madaniyat va istirohat bog‘lari","Маданият ва истироҳат боғлари","Mádeniyat hám dem alıw baǵları","Парки культуры и отдыха","Parks of culture and recreation")),
"pensioners_per_10k_regional":(1377,"per 10,000 population","neutral","social",L("Pensiya va nafaqa oluvchilar (10 000 kishiga)","Пенсия ва нафақа олувчилар (10 000 кишига)","Pensiya hám járdem alıwshılar (10 000 kisige)","Получатели пенсий и пособий (на 10 000 населения)","Pension and benefit recipients (per 10,000 population)")),
"avg_pension_regional":(1386,"thousand UZS, current prices","higher_better","social",L("O‘rtacha oylik pensiya (ming so‘m, joriy narxlarda)","Ўртача ойлик пенсия (минг сўм, жорий нархларда)","Ortasha aylıq pensiya (mıń som, házirgi bahalarda)","Средняя месячная пенсия (тыс. сум, текущие цены)","Average monthly pension (thousand UZS, current prices)")),
"poverty_rate_regional":(3495,"%","higher_worse","social",L("Kambag‘allik darajasi (%)","Камбағаллик даражаси (%)","Kámbaǵallıq dárejesi (%)","Уровень бедности (%)","Poverty rate (%)")),
"income_pc_regional":(329,"thousand UZS, current prices","higher_better","social",L("Jon boshiga umumiy daromad (ming so‘m, joriy narxlarda)","Жон бошига умумий даромад (минг сўм, жорий нархларда)","Jan basına ulıwma dáramat (mıń som, házirgi bahalarda)","Общий доход на душу населения (тыс. сум, текущие цены)","Total income per capita (thousand UZS, current prices)")),
"income_real_growth_regional":(434,"% of previous year","higher_better","social",L("Jon boshiga real daromad o‘sishi (oldingi yilga, %)","Жон бошига реал даромад ўсиши (олдинги йилга, %)","Jan basına real dáramat ósiwi (aldıńǵı jılǵa, %)","Рост реального дохода на душу населения (% к пред. году)","Real income per capita growth (% of previous year)")),
"registered_crimes_regional":(800,"units per year","higher_worse","social",L("Qayd etilgan jinoyatlar","Қайд этилган жиноятлар","Dizimge alınǵan jınayatlar","Зарегистрированные преступления","Registered crimes")),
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
    panel_path = ROOT / "data/SIAT_panel.csv"
    panel = list(csv.DictReader(open(panel_path, encoding="utf-8-sig")))
    district_codes = {r["soato_code"] for r in panel}
    assert len(district_codes) == 206
    pop_present = {(r["soato_code"], r["year"]) for r in panel
                   if r["population"].strip() and float(r["population"]) > 0}

    catalogue = get("https://api.siat.stat.uz/sdmx/")
    section = next(s for s in catalogue["results"] if s["code"].startswith("2."))
    leaves = []

    def walk(node, path=""):
        p = f"{path} > {node['name_en']}" if path else node["name_en"]
        if not node.get("children"):
            leaves.append((node, p))
        for child in node.get("children") or []:
            walk(child, p)

    walk(section)
    annual = [(n, p) for n, p in leaves if n.get("period") == "Yillik"
              and p.split(" > ")[1] in ("Social sphere",
                                         "Population Living standards")]

    def inventory_one(item):
        node, path = item
        try:
            data = fetch_dataset(node["id"])
        except Exception as e:
            return {"id": node["id"], "code": node["code"],
                    "name_en": node["name_en"], "path": path,
                    "geography": "error", "error": str(e)[:160]}
        rows = data["data"]
        codes = [str(r.get("Code", "")).strip() for r in rows]
        years = sorted({k for r in rows for k in r
                        if len(k) == 4 and k.isdigit()})
        md = {m.get("name_en"): m.get("value_en")
              for m in data["metadata"] if m.get("value_en")}
        district_rows = sum(c in district_codes for c in codes)
        if district_rows:
            geography = "district"
        elif set(codes) <= REGION_CODES | {"1700"} and len(codes) > 1:
            geography = "regional"
        elif codes == ["1700"]:
            geography = "national"
        else:
            geography = "other"
        return {"id": node["id"], "code": node["code"],
                "name_en": node["name_en"], "path": path, "rows": len(rows),
                "district_rows": district_rows, "geography": geography,
                "years": [int(years[0]), int(years[-1])] if years else None,
                "unit": md.get("Unit of measurement"), "_data": data}

    with ThreadPoolExecutor(max_workers=6) as pool:
        inventory = list(pool.map(inventory_one, annual))
    by_id = {e["id"]: e for e in inventory}

    # Extra district series outside section 2 (housing stock, commissioned).
    extra_ids = [v[0] for v in DISTRICT.values()
                 if isinstance(v[0], int) and v[0] not in by_id]
    with ThreadPoolExecutor(max_workers=6) as pool:
        extra = list(pool.map(fetch_dataset, extra_ids + PUPIL_COMPONENTS))
    extra_data = dict(zip(extra_ids + PUPIL_COMPONENTS, extra))

    def district_values(data):
        """{(code, year): value}; placeholder all-zero years dropped whole,
        zeros for not-yet-formed districts dropped, other zeros kept."""
        raw = {}
        for row in data["data"]:
            code = str(row.get("Code", "")).strip()
            if code not in district_codes:
                continue
            for k, v in row.items():
                if len(k) == 4 and k.isdigit() and v not in (None, ""):
                    raw.setdefault(k, {})[code] = float(v)
        vals = {}
        for year, per_code in raw.items():
            if all(v == 0 for v in per_code.values()):
                continue  # placeholder year, never published
            for code, fv in per_code.items():
                if fv == 0 and (code, year) not in pop_present:
                    continue
                vals[(code, year)] = fv
        return vals

    values = {}
    for iid, (did, unit, polarity, theme, labels) in DISTRICT.items():
        if did == "derived":
            totals = {}
            for comp in PUPIL_COMPONENTS:
                for (code, year), fv in district_values(
                        extra_data[comp]).items():
                    totals[(code, year)] = totals.get((code, year), 0) + fv
            vals = {k: v for k, v in totals.items() if v > 0}
        else:
            data = by_id[did]["_data"] if did in by_id else extra_data[did]
            if did in by_id:
                assert by_id[did]["geography"] == "district", iid
            vals = district_values(data)
        assert vals and any(v > 0 for v in vals.values()), iid
        assert len({c for c, _ in vals}) >= 190, (iid, len({c for c, _ in vals}))  # housing totals end 2018: 200/206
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
    for iid, (did, unit, polarity, theme, labels) in DISTRICT.items():
        calc = ("sum of " + "+".join(map(str, PUPIL_COMPONENTS))
                if did == "derived" else str(did))
        urls = (" ".join(f"https://siat.stat.uz/data/{c}/"
                         for c in PUPIL_COMPONENTS)
                if did == "derived" else f"https://siat.stat.uz/data/{did}/")
        row = {"indicator_id": iid, "label": labels["en"].split(" (")[0],
               "unit": unit, "SIAT calculation": calc, "series URLs": urls}
        if iid in known:
            dictionary = [row if r["indicator_id"] == iid else r
                          for r in dictionary]
        else:
            dictionary.append(row)
    with open(dict_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dictionary[0]))
        w.writeheader()
        w.writerows(dictionary)

    # --- regional context file + embedded copy ---
    ctx_records, ctx = [], {"indicators": {}}
    for iid, (did, unit, polarity, theme, labels) in REGIONAL.items():
        entry = by_id[did]
        assert entry["geography"] == "regional", f"{iid}: {entry['geography']}"
        raw = {}
        for row in entry["_data"]["data"]:
            code = str(row.get("Code", "")).strip()
            if code not in REGION_CODES:
                continue
            for k, v in row.items():
                if len(k) == 4 and k.isdigit() and v not in (None, ""):
                    raw.setdefault(k, {})[code] = float(v)
        latest = {}
        for year, per_code in raw.items():
            if all(v == 0 for v in per_code.values()):
                continue  # placeholder year
            for code, fv in per_code.items():
                ctx_records.append({"indicator_id": iid,
                                    "geography_code": code,
                                    "year": int(year), "value": fv,
                                    "unit": unit,
                                    "spatial_support": "regional_context",
                                    "source_url":
                                        f"https://siat.stat.uz/data/{did}/"})
                if code not in latest or int(year) > latest[code][0]:
                    latest[code] = [int(year), fv]
        assert len(latest) >= 13, iid
        ctx["indicators"][iid] = {"unit": unit,
                                  "spatial_support": "regional_context",
                                  "polarity": polarity,
                                  "source_dataset": did, "latest": latest}
    ctx_records.sort(key=lambda r: (r["indicator_id"], r["geography_code"],
                                    r["year"]))
    with open(ROOT / "data/social_context.csv", "w", encoding="utf-8",
              newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ctx_records[0]))
        w.writeheader()
        w.writerows(ctx_records)
    (ROOT / "data/social_context.json").write_text(
        json.dumps(ctx, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    index_path = ROOT / "index.html"
    html = index_path.read_text(encoding="utf-8")
    block = "/*SOCCTX_START*/const SOCCTX=" + json.dumps(
        ctx, ensure_ascii=False, separators=(",", ":")) + ";/*SOCCTX_END*/"
    if "/*SOCCTX_START*/" in html:
        html = re.sub(r"/\*SOCCTX_START\*/.*?/\*SOCCTX_END\*/", block,
                      html, flags=re.S)
    else:
        html = html.replace("const HIST=", block + "\nconst HIST=", 1)
    index_path.write_text(html, encoding="utf-8")

    # --- registry ---
    reg_path = ROOT / "data/indicator_registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    existing = {i["indicator_id"] for i in reg["indicators"]}
    for group, support in ((DISTRICT, "district_measured"),
                           (REGIONAL, "regional_context")):
        for iid, (did, unit, polarity, theme, labels) in group.items():
            if support == "district_measured":
                vals = values[iid]
                coverage = {"districts_with_data": len({c for c, _ in vals}),
                            "districts_total": 206,
                            "observations": len(vals),
                            "years": [min(int(y) for _, y in vals),
                                      max(int(y) for _, y in vals)]}
                urls = ([f"https://siat.stat.uz/data/{c}/"
                         for c in PUPIL_COMPONENTS]
                        if did == "derived"
                        else [f"https://siat.stat.uz/data/{did}/"])
                calc = ("sum of SIAT " + "+".join(map(str, PUPIL_COMPONENTS))
                        + " (pupils by single age 7-18+)"
                        if did == "derived" else str(did))
            else:
                recs = [r for r in ctx_records if r["indicator_id"] == iid]
                coverage = {"districts_with_data": 0, "districts_total": 206,
                            "observations": len(recs),
                            "years": [min(r["year"] for r in recs),
                                      max(r["year"] for r in recs)]}
                urls = [f"https://siat.stat.uz/data/{did}/"]
                calc = str(did)
            entry = {
                "indicator_id": iid, "theme": theme, "tier": "extended"
                if support == "district_measured" else "context",
                "spatial_support": support, "unit": unit,
                "polarity": polarity, "quality_flag": "official",
                "source": "SIAT — National Statistics Agency of Uzbekistan",
                "source_urls": urls, "calculation": calc,
                "licence": "Official aggregate statistics reusable with "
                           "attribution (see docs/DATA_POLICY.md)",
                "coverage": coverage,
                "update_frequency": "annual (SIAT publication cycle)",
                "update_path": "scripts/build_siat_social.py (Phase 8.3)",
                "labels": labels, "definition": None,
                "definition_status": "pending — formal five-language "
                                     "definitions in Phase 13.1; Karakalpak "
                                     "labels pending native review",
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
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=1),
                        encoding="utf-8")

    # --- inventory document ---
    geo_counts = Counter(e["geography"] for e in inventory)
    subsections = {}
    for node, path in leaves:
        sub = path.split(" > ")[1]
        subsections.setdefault(sub, [0, 0])
        subsections[sub][0] += 1
    for e in inventory:
        subsections[e["path"].split(" > ")[1]][1] += 1
    selected_ids = {v[0]: k for k, v in {**DISTRICT, **REGIONAL}.items()
                    if isinstance(v[0], int)}
    lines = [
        "# SIAT social statistics inventory (Phase 8.3)", "",
        "Generated by `scripts/build_siat_social.py`. Section 2 (Social",
        f"statistics) has {len(leaves)} leaf datasets; the {len(annual)} annual",
        "(period Yillik) datasets in Social sphere and Population Living",
        "standards were geography-verified at source (district rows matched",
        "against the 206 SOATO codes, regional rows against the 14 region",
        "codes). Demography and Labor market are covered by the core panel;",
        "quarterly/not-updated datasets are catalogued by count only.",
        "",
        f"Annual geography: district {geo_counts['district']}, regional "
        f"{geo_counts['regional']}, national {geo_counts['national']}, other "
        f"{geo_counts['other']}, errors {geo_counts['error']}.",
        "",
        "| Subsection | Leaf datasets | Annual, geography-verified |",
        "|---|---|---|",
    ]
    for sub, (total, ann) in subsections.items():
        lines.append(f"| {sub} | {total} | {ann} |")
    lines += [
        "",
        "## Published (admission test passed)", "",
        "District series are columns in `data/SIAT_panel.csv`; regional",
        "context is in `data/social_context.csv`. The central finding:",
        "schools, teachers and preschool are regional-only in SIAT — at",
        "district level SIAT publishes pupils by single age (summed here",
        "as derived `pupils_total`), hospitals/doctors/beds, vaccination,",
        "infectious-disease incidence, housing stock, and commissioned",
        "facilities/networks. A year in which every district value is zero",
        "is a placeholder year and is dropped whole (pupils 2025,",
        "vaccination 2023, disease incidence 2024 (measles also 2012-13/",
        "2016-17, which may be genuine elimination years — shown missing,",
        "not zero, because placeholder and genuine cannot be separated),",
        "housing-stock totals",
        "2019-2025, so those totals run 2010-2018, are discontinued, and",
        "cover 200/206 districts — six districts formed after 2018 have",
        "no housing-stock total, published as missing, never zero).",
        "A zero for a district that did not yet exist that year is missing;",
        "other zeros are kept as measured. Nominal pension/income series",
        "are labelled current prices; real income growth is the real-terms",
        "companion. The 11 housing-stock district series catalogued in",
        "Phase 7.1 (SIAT 1244, 1245, 2629, 2630, 1247-1252, 2631) are",
        "published here except 2631, already in the panel as `water_share`.",
        "",
        "| Indicator | SIAT dataset | Geography | Years | Unit |",
        "|---|---|---|---|---|",
    ]
    for iid, (did, unit, polarity, theme, labels) in \
            {**DISTRICT, **REGIONAL}.items():
        if did == "derived":
            lines.append(f"| {iid} | sum of 2898-2909 | district | "
                         f"{min(y for _, y in values[iid])}-"
                         f"{max(y for _, y in values[iid])} | {unit} |")
        elif did in by_id:
            e = by_id[did]
            lines.append(f"| {iid} | [{did}](https://siat.stat.uz/data/{did}/) "
                         f"| {e['geography']} | {e['years'][0]}-{e['years'][1]} "
                         f"| {unit} |")
        else:
            vals = values[iid]
            lines.append(f"| {iid} | [{did}](https://siat.stat.uz/data/{did}/) "
                         f"| district | {min(y for _, y in vals)}-"
                         f"{max(y for _, y in vals)} | {unit} |")
    lines += ["", "## Excluded after admission review", ""]
    for did, reason in EXCLUDED.items():
        e = by_id.get(did, {})
        lines.append(f"- [{did}](https://siat.stat.uz/data/{did}/) "
                     f"{e.get('name_en', '')}: {reason}.")
    lines += [
        "- Pupil age/sex breakdowns (2880-2910) are catalogued below; only",
        "  the derived total is published on the profile.",
        "- Culture, tourism, science, disability and most health-specialty",
        "  series are national-only; crime, higher/vocational education and",
        "  social protection are regional-only (headline regional series",
        "  published as context above, the rest catalogued by count).",
        "",
        "## District-level annual datasets (all geography-verified)", "",
        "| SIAT dataset | Years | Unit | Name |", "|---|---|---|---|",
    ]
    for e in sorted((e for e in inventory if e["geography"] == "district"),
                    key=lambda e: e["code"]):
        mark = " **published**" if e["id"] in selected_ids else ""
        lines.append(f"| [{e['id']}](https://siat.stat.uz/data/{e['id']}/){mark} "
                     f"| {e['years'][0]}-{e['years'][1]} | {e.get('unit') or ''} "
                     f"| {e['name_en']} |")
    lines += ["", "## Regional / national / other annual datasets (counts)", "",
              f"Regional {geo_counts['regional']}, national "
              f"{geo_counts['national']}, other {geo_counts['other']} — headline",
              "regional series published as context above; the rest are",
              "breakdowns by sex, age, specialty, ownership or product,",
              "catalogued here by count and available in SIAT section 2 for",
              "later phases.", ""]
    (ROOT / "docs/SIAT_SOCIAL_INVENTORY.md").write_text(
        "\n".join(lines), encoding="utf-8")
    print(f"leaves {len(leaves)} annual {len(annual)} "
          f"geography {dict(geo_counts)}")
    for iid, vals in values.items():
        print(iid, len(vals), "obs", len({c for c, _ in vals}), "districts",
              min(y for _, y in vals), max(y for _, y in vals))
    print("regional context records", len(ctx_records))


if __name__ == "__main__":
    main()
