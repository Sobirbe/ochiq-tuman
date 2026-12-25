#!/usr/bin/env python3
"""Register the IMRS/HSE Atlas series in the indicator registry.

The IMRS rating (v1.0.1) and context panels (v1.0.2) shipped without
registry entries, so the headline indicator count understated what
the site publishes and the codebook omitted them (2026-12-25 critical
review). This adds six entries with five-language labels/definitions
and honest spatial support; idempotent. Run from repo root, then
scripts/build_data_centre.py to refresh codebook/manifest/workbook.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIC = ("Transcribed with attribution to IMRS/HSE Atlas (2026); attribution "
       "is not a licence — no CC BY or other reuse licence is claimed "
       "over the Atlas tables (see LICENSE-DATA.md)")
SRC = "IMRS/HSE Atlas: Impact of changing water-climate conditions on the economic development of Uzbekistan (2026)"

def L(uz, cy, kaa, ru, en):
    return {"uz-Latn": uz, "uz-Cyrl": cy, "kaa": kaa, "ru": ru, "en": en}

ENTRIES = [
 dict(indicator_id="imrs_adaptation_rating", theme="environment",
      tier="context", spatial_support="district_measured",
      unit="rank (1 = greatest adaptation need)", polarity="higher_worse",
      quality_flag="secondary", source=SRC + ", p. 74; method pp. 7-10",
      source_urls=[], calculation="Transcribed as printed; not recomputed",
      licence=LIC, coverage={"districts_with_data": 22, "districts_total": 206,
                             "observations": 22, "years": None},
      labels=L("IMRS/HSE moslashuv reytingi (Atlas, 74-bet)",
               "IMRS/HSE мослашув рейтинги (Атлас, 74-бет)",
               "IMRS/HSE iyiklesiw reytingi (Atlas, 74-bet)",
               "Рейтинг адаптации IMRS/HSE (Атлас, с. 74)",
               "IMRS/HSE adaptation rating (Atlas p. 74)"),
      definition=L(
        "Atlasning 195 shahar/tumani ichida uch yoki undan ko‘p iqlim xavfi bo‘yicha yuqori 25% ga kirgan 22 birlik reytingi, uch SSP ssenariysi bo‘yicha, chop etilganidek ko‘chirilgan. Ro‘yxatda yo‘qlik past xavf degani emas; Atlas birliklari saytning 206 tumani bilan har doim mos kelmaydi.",
        "Атласнинг 195 шаҳар/тумани ичида уч ёки ундан кўп иқлим хавфи бўйича юқори 25% га кирган 22 бирлик рейтинги, уч SSP сценарийси бўйича, чоп этилганидек кўчирилган. Рўйхатда йўқлик паст хавф дегани эмас; Атлас бирликлари сайтнинг 206 тумани билан ҳар доим мос келмайди.",
        "Atlastıń 195 qala/rayonı ishinde úsh yamasa onnan kóp klimat qáwpi boyınsha joqarı 25% ke kirgen 22 birlik reytingi, úsh SSP scenariysi boyınsha, basılǵanınday kóshirilgen. Dizimde joqlıq tómen qáwip degendi bildirmeydi; Atlas birlikleri sayttıń 206 rayonı menen hár dayım sáykes kelmeydi.",
        "Рейтинг 22 единиц из 195 городов/районов Атласа, вошедших в верхние 25% по трём и более климатическим рискам, по трём сценариям SSP, переписан как напечатано. Отсутствие в таблице не означает низкий риск; единицы Атласа не всегда совпадают с 206 районами сайта.",
        "Ranks of the 22 units, among the Atlas's 195 cities/districts, in the top 25% for three or more climate risks under three SSP scenarios, transcribed as printed. Absence from the table does not mean low risk; Atlas units do not always match this site's 206 districts.")),
 dict(indicator_id="imrs_flood_deaths", theme="environment", tier="context",
      spatial_support="regional_context", unit="expected deaths per year",
      polarity="higher_worse", quality_flag="secondary",
      source=SRC + ", p. 28 (Country Risk Profile: Uzbekistan, CAREC 2022)",
      source_urls=[], calculation="Transcribed as printed; modelled expected annual impact",
      licence=LIC, coverage={"districts_with_data": 0, "districts_total": 206,
                             "observations": 14, "years": None},
      labels=L("Toshqindan kutilayotgan o‘limlar (hudud, yiliga)",
               "Тошқиндан кутилаётган ўлимлар (ҳудуд, йилига)",
               "Tasqınnan kútilip atırǵan ólimler (aymaq, jılına)",
               "Ожидаемые смерти от наводнений (регион, в год)",
               "Expected flood deaths (region, per year)"),
      definition=L("Hudud bo‘yicha toshqindan o‘rtacha yillik kutilayotgan o‘limlar, modellashtirilgan; bitta yilning kuzatilgan soni emas va tuman qiymati emas.",
                   "Ҳудуд бўйича тошқиндан ўртача йиллик кутилаётган ўлимлар, моделлаштирилган; битта йилнинг кузатилган сони эмас ва туман қиймати эмас.",
                   "Aymaq boyınsha tasqınnan ortasha jıllıq kútilip atırǵan ólimler, modellestirilgen; bir jıldıń baqlanǵan sanı emes hám rayon mánisi emes.",
                   "Среднегодовые ожидаемые смерти от наводнений по региону, модельная оценка; не наблюдаемое число одного года и не районное значение.",
                   "Expected average annual flood deaths by region, modelled; not an observed count for a single year and not a district value and must never be copied into districts.")),
 dict(indicator_id="imrs_flood_losses", theme="environment", tier="context",
      spatial_support="regional_context", unit="USD million per year (expected)",
      polarity="higher_worse", quality_flag="secondary",
      source=SRC + ", p. 28 (Country Risk Profile: Uzbekistan, CAREC 2022)",
      source_urls=[], calculation="Transcribed as printed; modelled expected annual impact",
      licence=LIC, coverage={"districts_with_data": 0, "districts_total": 206,
                             "observations": 14, "years": None},
      labels=L("Toshqin zarari (hudud, yiliga mln AQSh dollari)",
               "Тошқин зарари (ҳудуд, йилига млн АҚШ доллари)",
               "Tasqın zıyanı (aymaq, jılına mln AQSh dolları)",
               "Ущерб от наводнений (регион, млн долл. США в год)",
               "Flood losses (region, USD million per year)"),
      definition=L("Hudud bo‘yicha toshqinning o‘rtacha yillik kutilayotgan zarari, modellashtirilgan; tuman qiymati emas.",
                   "Ҳудуд бўйича тошқиннинг ўртача йиллик кутилаётган зарари, моделлаштирилган; туман қиймати эмас.",
                   "Aymaq boyınsha tasqınnıń ortasha jıllıq kútilip atırǵan zıyanı, modellestirilgen; rayon mánisi emes.",
                   "Среднегодовой ожидаемый ущерб от наводнений по региону, модельная оценка; не районное значение.",
                   "Expected average annual flood losses by region, modelled; not a district value and must never be copied into districts.")),
 dict(indicator_id="imrs_flood_affected", theme="environment", tier="context",
      spatial_support="regional_context", unit="expected people affected per year",
      polarity="higher_worse", quality_flag="secondary",
      source=SRC + ", p. 28 (Country Risk Profile: Uzbekistan, CAREC 2022)",
      source_urls=[], calculation="Transcribed as printed; modelled expected annual impact",
      licence=LIC, coverage={"districts_with_data": 0, "districts_total": 206,
                             "observations": 14, "years": None},
      labels=L("Toshqindan aziyat chekuvchilar (hudud, yiliga)",
               "Тошқиндан азият чекувчилар (ҳудуд, йилига)",
               "Tasqınnan jábirleniwshiler (aymaq, jılına)",
               "Пострадавшие от наводнений (регион, в год)",
               "People affected by floods (region, per year)"),
      definition=L("Hudud bo‘yicha toshqindan o‘rtacha yilda aziyat chekishi kutilayotgan aholi, modellashtirilgan; tuman qiymati emas.",
                   "Ҳудуд бўйича тошқиндан ўртача йилда азият чекиши кутилаётган аҳоли, моделлаштирилган; туман қиймати эмас.",
                   "Aymaq boyınsha tasqınnan ortasha jılda jábirleniwi kútilip atırǵan xalıq, modellestirilgen; rayon mánisi emes.",
                   "Ожидаемое среднегодовое число пострадавших от наводнений по региону, модельная оценка; не районное значение.",
                   "Expected average annual people affected by floods by region, modelled; not a district value and must never be copied into districts.")),
 dict(indicator_id="imrs_urban_share", theme="demography", tier="context",
      spatial_support="regional_context", unit="% urban population",
      polarity="neutral", quality_flag="secondary",
      source=SRC + ", p. 52 (year not stated there)",
      source_urls=[], calculation="Transcribed as printed; population-weighted mean of the regional shares is 50.1% (45.6% excluding Tashkent city), against 54.5% in the Atlas p. 53 text",
      licence=LIC, coverage={"districts_with_data": 0, "districts_total": 206,
                             "observations": 14, "years": None},
      labels=L("Shahar aholisi ulushi (hudud, Atlas 52-bet)",
               "Шаҳар аҳолиси улуши (ҳудуд, Атлас 52-бет)",
               "Qala xalqı úlesi (aymaq, Atlas 52-bet)",
               "Доля городского населения (регион, Атлас с. 52)",
               "Urban population share (region, Atlas p. 52)"),
      definition=L("Hududlar bo‘yicha shahar aholisi ulushi Atlasda chop etilganidek (yili ko‘rsatilmagan). Hududiy ulushlarning aholi bilan vaznlangan o‘rtachasi 50,1% (Toshkent shaharisiz 45,6%), Atlas 53-betidagi 54,5% bilan mos kelmaydi; har ikki raqamni keltirishdan oldin SIAT bilan tekshiring. Tuman qiymati emas.",
                   "Ҳудудлар бўйича шаҳар аҳолиси улуши Атласда чоп этилганидек (йили кўрсатилмаган). Ҳудудий улушларнинг аҳоли билан вазнланган ўртачаси 50,1% (Тошкент шаҳарисиз 45,6%), Атлас 53-бетидаги 54,5% билан мос келмайди; ҳар икки рақамни келтиришдан олдин SIAT билан текширинг. Туман қиймати эмас.",
                   "Aymaqlar boyınsha qala xalqı úlesi Atlasta basılǵanınday (jılı kórsetilmegen). Aymaqlıq úleslerdiń xalıq penen salmaqlanǵan ortashası 50,1% (Tashkent qalasız 45,6%), Atlas 53-betindegi 54,5% penen sáykes kelmeydi; eki sandı da keltiriwden aldın SIAT penen tekseriń. Rayon mánisi emes.",
                   "Доля городского населения по регионам, как напечатано в Атласе (год там не указан). Средневзвешенная по населению величина региональных долей — 50,1% (без города Ташкента 45,6%), что не совпадает с 54,5% в тексте Атласа на с. 53; сверьтесь с SIAT, прежде чем цитировать любую цифру. Не районное значение.",
                   "Urban population share by region as printed in the Atlas (year not stated there). The population-weighted mean of the regional shares is 50.1% (45.6% excluding Tashkent city), against 54.5% in the Atlas p. 53 text; verify against SIAT before citing either figure. Regional context only: not a district value.")),
 dict(indicator_id="imrs_census_2026_preliminary", theme="demography",
      tier="document", spatial_support="national_context",
      unit="people (preliminary, >39 million as printed)", polarity="neutral",
      quality_flag="secondary", source=SRC + ", pp. 53-54",
      source_urls=[], calculation="Transcribed as printed; no district breakdown in the Atlas",
      licence=LIC, coverage={"districts_with_data": 0, "districts_total": 206,
                             "observations": 1, "years": [2026, 2026]},
      labels=L("2026 aholini ro‘yxatga olish, dastlabki (Atlas)",
               "2026 аҳолини рўйхатга олиш, дастлабки (Атлас)",
               "2026 xalıq dizimi, dáslepki (Atlas)",
               "Перепись 2026 года, предварительная (Атлас)",
               "2026 census, preliminary (Atlas)"),
      definition=L("Atlasda keltirilgan dastlabki 2026 ro‘yxatga olish natijasi (39 milliondan ortiq) va IMRSning 2050-yilgacha 50 million prognozi; tumanlar kesimi yo‘q, sayt paneli va prognozi o‘rniga ishlatilmaydi.",
                   "Атласда келтирилган дастлабки 2026 рўйхатга олиш натижаси (39 миллиондан ортиқ) ва IMRSнинг 2050-йилгача 50 миллион прогнози; туманлар кесими йўқ, сайт панели ва прогнози ўрнига ишлатилмайди.",
                   "Atlasta keltirilgen dáslepki 2026 dizim nátiyjesi (39 millionnan artıq) hám IMRStıń 2050-jılǵa shekem 50 million prognozı; rayonlar kesimi joq, sayt paneli hám prognozı ornına isletilmeydi.",
                   "Предварительный результат переписи 2026 года из Атласа (более 39 миллионов) и прогноз IMRS 50 миллионов к 2050 году; районного разреза нет, панель и прогноз сайта не заменяет.",
                   "Preliminary 2026 census result as cited in the Atlas (over 39 million) and the IMRS forecast of 50 million by 2050; no district breakdown, and it does not replace this site's panel or projection.")),
]

def main():
    path = ROOT / "data/indicator_registry.json"
    reg = json.loads(path.read_text(encoding="utf-8"))
    existing = {i["indicator_id"]: i for i in reg["indicators"]}
    added = 0
    for e in ENTRIES:
        e = dict(e)
        # Definitions must name the indicator label (checker rule).
        e["definition"] = {
            lang: (text if e["labels"][lang] in text
                   else f"«{e['labels'][lang]}». {text}")
            for lang, text in e["definition"].items()}
        e["definition_status"] = ("drafted from registry fields; native "
                                  "review pending")
        e["update_frequency"] = "one-off transcription (Atlas 2026)"
        e["update_path"] = ("scripts/build_imrs_rating.py / "
                            "scripts/build_imrs_context.py; re-transcribe "
                            "only from a new Atlas edition")
        if e["indicator_id"] in existing:
            existing[e["indicator_id"]].update(e)
        else:
            reg["indicators"].append(e)
            added += 1
    from collections import Counter
    counts = Counter(i["spatial_support"] for i in reg["indicators"])
    reg["notes"] = (
        "Coverage computed from data/SIAT_panel.csv. Missing values stay "
        "missing, never zero. Regional values are never substituted for "
        "district values. See docs/GAPS.md and docs/ROADMAP.md. "
        f"Registry: {len(reg['indicators'])} indicators = "
        f"{counts['district_measured']} district-measured + "
        f"{counts['district_aggregated_grid']} district-aggregated grid + "
        f"{counts['regional_context']} regional context + "
        f"{counts['national_context']} national context + "
        f"{counts['point_station']} point/current. Only the first two "
        "classes are district-level; IMRS/HSE Atlas series registered "
        "2026-12-25 (scripts/register_imrs_indicators.py).")
    path.write_text(json.dumps(reg, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(f"registry: {len(reg['indicators'])} indicators "
          f"({added} IMRS added) {dict(counts)}")

if __name__ == "__main__":
    main()
