#!/usr/bin/env python3
"""Phase 8.1 administrative history: build data/admin_crosswalk.json v2,
embed ADMIN into index.html, generate docs/ADMIN_HISTORY.md.
Legal act date, SIAT first panel year (effect_year) and series-break year
are kept distinct. Confidence: official_act (lex.uz/president.uz text seen),
siat_note (SIAT metadata), secondary_report (news/agency reporting an act),
inferred_break (panel detection only). Never invent an act."""
import json, re
from pathlib import Path
root = Path(__file__).resolve().parent.parent

def ev(id, type, date, effect, districts, conf, act, url, note, former=None, aliases=None):
    e = {"id": id, "type": type, "date": date, "effect_year": effect,
         "districts": [{"soato_code": s, "role": r} for s, r in districts],
         "confidence": conf, "source_act": act, "source_url": url, "note_en": note}
    if former: e["former_name"] = former
    if aliases: e["aliases"] = aliases
    return e

EVENTS = [
 ev("bandixon_abolished_2010","merger","2010-12-04",2011,
    [("1722203","abolished"),("1722215","absorbing")],"official_act",
    "Senate decision 134-II 2010-12-04; Legislative Chamber 181-II 2010-11-03",
    "https://lex.uz/docs/-2949691",
    "Bandixon district abolished and merged into Qiziriq; re-established 2019 (see bandixon_reestablished_2019)."),
 ev("namangan_boundary_2015","boundary_transfer","2015-12-04",2016,
    [("1714401","gaining"),("1714212","losing"),("1714229","losing"),("1714224","losing"),
     ("1714242","losing"),("1714207","losing"),("1714236","losing")],"official_act",
    "Legislative Chamber 267-III 2015-11-04; Senate SQ-73-III 2015-12-04; Cabinet resolution 179 2016-05-31",
    "https://kadrovik.uz/oz/doc?id=468899_o‘zbekiston_respublikasi_vazirlar_mahkamasining_31_05_2016_y_179-son_o‘zbekiston_respublikasi_oliy_majlisi_qonunchilik_palatasi_hamda_senatining_namangan_viloyatining_namangan_shahri_namangan_uychi_to‘raqo‘rg‘on_yangiqo‘rg‘on_kosonsoy_va_chortoq_tumanlari_chegaralarini_o‘zgartirish_to‘g‘risidagi_qarorlarini_amalga_oshirish_chora-tadbirlari_to‘g‘risidagi_qarori&prodid=1_vse_zakonodatelstvo_uzbekistana",
    "Boundaries of Namangan city and Namangan, Uychi, To'raqo'rg'on, Yangiqo'rg'on, Kosonsoy and Chortoq districts changed."),
 ev("zomin_zarbdor_2017","boundary_transfer","2017-05-27",2018,
    [("1708220","gaining"),("1708218","losing")],"secondary_report",
    "Senate plenary decision 2017-05-27 (act number not retrieved)",
    "http://kun.uz/news/2017/05/29/zomin-va-zarbdor-tumanlari-cegaralari-uzgartirilmokda",
    "Over 20,000 ha of cotton/grain land transferred from Zomin to Zarbdor as Zomin moved away from cotton/grain; explains Zarbdor +25.3% population break in 2018."),
 ev("shahrisabz_city_2017","formation","2017-07-11",2018,
    [("1710405","new"),("1710245","parent")],"official_act",
    "Presidential resolution PQ-3124 2017-07-11",
    "https://lex.uz/mact/-3262295",
    "Shahrisabz city hokimiyat established; city moved to regional-subordination category, separated from Shahrisabz district in statistics from 2018; explains district -34.2% break."),
 ev("xiva_city_2017","formation","2017-07-11",2018,
    [("1733406","new"),("1733226","parent")],"official_act",
    "Presidential resolution PQ-3124 2017-07-11",
    "https://lex.uz/mact/-3262295",
    "Khiva city hokimiyat established and Xiva city/district boundaries changed; city regional-subordination from 2018 in statistics; explains Xiva district -34.7% break."),
 ev("nurafshon_rename_2017","rename","2017-08-24",2018,
    [("1727401","renamed"),("1727253","losing")],"secondary_report",
    "Senate decision SQ-207-III 2017-08-24",
    "http://news.muz.uz/news/47647/to-ytepa-shahri-nomi-nurafshon-shahri-deb-o-zgartirildi",
    "To'ytepa renamed Nurafshon, made regional-subordination city and Tashkent region centre; boundary with O'rtachirchiq changed (city territory 3,248.2 ha); contributes to O'rtachirchiq -21.0% break in 2018.",
    former="Töytepa", aliases=["Töytepa","To‘ytepa","Toytepa","Тўйтепа","Тойтепа"]),
 ev("taxiatosh_formation_2017","formation","2017-08-09",2018,
    [("1735228","new"),("1735236","parent")],"siat_note",
    "SIAT metadata: Taxiatosh city closed 2013, formed 2018 as Taxiatosh district; secondary sources date establishment 2017-08-09",
    "https://siat.stat.uz/data/2435/",
    "Taxiatosh district split from Xo'jayli; explains Xo'jayli -33.0% break in 2018. Official act text not retrieved."),
 ev("toshkent_district_2017","formation","2017-11-03",2018,
    [("1727265","new"),("1727237","parent")],"official_act",
    "Presidential resolution PQ-3375 2017-11-03",
    "https://president.uz/oz/lists/view/808",
    "Toshkent district formed within former Zangiota territory; with city separations explains Zangiota -65.2% break in 2018."),
 ev("ohangaron_city_2017","formation","2017-11-03",2018,
    [("1727415","new"),("1727212","parent")],"official_act",
    "Presidential resolution PQ-3375 2017-11-03",
    "https://president.uz/oz/lists/view/808",
    "Ohangaron city hokimiyat / regional-subordination city established; explains Ohangaron district -26.7% break in 2018."),
 ev("yangiyol_city_2017","formation","2017-11-03",2018,
    [("1727424","new"),("1727259","parent")],"official_act",
    "Presidential resolution PQ-3375 2017-11-03",
    "https://president.uz/oz/lists/view/808",
    "Yangiyo'l city hokimiyat / regional-subordination city established; explains Yangiyo'l district -24.0% break in 2018."),
 ev("gozgon_city_2019","formation","2019-05-03",2020,
    [("1712412","new"),("1712238","parent")],"secondary_report",
    "Legislative Chamber 2491-III 2019-05-02; Senate SQ-419-III 2019-05-03; Cabinet resolution 584 2020-09-24",
    "https://www.gazeta.uz/oz/2019/06/20/gozgon/",
    "G'ozg'on settlement converted to G'ozg'on city, regional-subordination, separated from Nurota district; SIAT first panel year 2020."),
 ev("bozatov_reestablished_2019","formation","2019-08-30",2020,
    [("1735209","new"),("1735212","parent"),("1735240","parent")],"official_act",
    "Legislative Chamber 2711-III 2019-08-27; Senate QQ-585-III 2019-08-30; Cabinet resolution 243 2020-04-18",
    "https://test.lex.uz/acts/-4794590",
    "Bo'zatov district re-established from parts of Kegeyli and Chimboy (earlier Bo'zatov existed 1979-2004, except 1988-1990); explains Kegeyli -19.1% break in 2020."),
 ev("namangan_xonobod_boundary_2019","boundary_transfer","2019-10-12",2020,
    [("1714401","gaining"),("1714224","losing"),("1714207","losing"),("1714212","losing"),
     ("1714242","losing"),("1703408","gaining"),("1703220","losing")],"secondary_report",
    "Senate decisions 2019-10-12 (23rd plenary; act numbers not retrieved)",
    "https://uza.uz/oz/posts/o-zbekiston-respublikasi-oliy-majlisi-senatining-yigirma-uch-12-10-2019",
    "3,665 ha transferred to Namangan city (Namangan district 2,592; Kosonsoy 528; Yangiqo'rg'on 362; To'raqo'rg'on 183); Xonobod city expanded by over 1,200 ha from Qo'rg'ontepa."),
 ev("boston_rename_2019","rename","2019-10-12",2020,
    [("1703209","renamed")],"secondary_report",
    "Legislative Chamber 2019-09-30; Senate 2019-10-12",
    "https://www.gazeta.uz/oz/2019/10/12/boz-boston/",
    "Bo'z district renamed Bo'ston. District centre settlement retained the name Bo'z in reports at the time.",
    former="Böz", aliases=["Böz","Bo‘z","Boz","Бўз","Буз"]),
 ev("bandixon_reestablished_2019","formation","2019-11-30",2020,
    [("1722203","new"),("1722215","parent"),("1722204","parent"),("1722214","parent")],"official_act",
    "Legislative Chamber 2932-III and Senate SQ-539-III 2019-11-30; Cabinet resolution 58 2020-01-31",
    "https://lex.uz/en/acts/-4720421?ONDATE=01.02.2020+00",
    "Bandixon district re-established; boundaries with Qiziriq, Boysun and Qumqo'rg'on changed; explains Qiziriq -33.5% break in 2020."),
 ev("tuproqqala_formation_2020","formation","2020-03-24",2021,
    [("1733221","new"),("1733220","parent")],"official_act",
    "Legislative Chamber 184-IV 2020-03-23; Senate SQ-61-IV 2020-03-24; Presidential resolution PQ-4671 2020-04-11",
    "https://lex.uz/en/docs/-5140108",
    "Tuproqqal'a district split from eastern Xazorasp (centre Pitnak, 15 mahallas); explains Xazorasp -20.3% break in 2021."),
 ev("yangihayot_formation_2020","formation","2020-09-11",2021,
    [("1726292","new"),("1726283","parent"),("1726264","parent"),("1727237","parent"),
     ("1727233","parent"),("1727259","parent"),("1727253","parent")],"official_act",
    "Legislative Chamber 443-IV 2020-09-08; Senate SQ-135-IV 2020-09-11; Presidential resolution PQ-4888 2020-11-11",
    "https://lex.uz/docs/-5094720",
    "Yangihayot district formed in Tashkent city from parts of Sirg'ali and Bektemir and transferred Tashkent-region land (Zangiota, Quyichirchiq, Yangiyo'l, O'rtachirchiq), 4,419.6 ha; explains Sirg'ali -33.3% break in 2021."),
 ev("tashkent_expansion_2021","boundary_transfer","2021-08-27",2022,
    [("1726283","gaining"),("1726264","gaining"),("1726269","gaining"),("1726290","gaining"),
     ("1727237","losing"),("1727239","losing"),("1727253","losing"),("1727248","losing")],"secondary_report",
    "Senate decision 2021-08-27 (18th plenary; act number not retrieved)",
    "https://www.gazeta.uz/oz/2021/08/27/tashkent/",
    "7,853.3 ha transferred from Tashkent region to Tashkent city (Zangiota to Sirg'ali 1,827.1; Yuqorichirchiq to Bektemir 490.0; O'rtachirchiq to Bektemir 1,134.2; Qibray to Mirzo Ulug'bek 2,294.6 and Yashnobod 2,107.4 ha; 42 mahallas, 95,872 residents) and 171.3 ha back to the region."),
 ev("kokdala_formation_2022","formation","2022-03-17",2023,
    [("1710240","new"),("1710242","parent")],"secondary_report",
    "Legislative Chamber 1901-IV 2022-03-02; Senate SQ-503-IV 2022-03-17; Presidential resolution 2022-04-19",
    "https://www.gazeta.uz/oz/2022/03/17/kokdala/",
    "Ko'kdala district established from part of Chiroqchi (centre Yettitom, 171,000 ha, about 176-177 thousand people, 32 mahallas). Legal formation 2022, not 2023; 2023 is first SIAT panel year and Chiroqchi -38.4% break year. This confirms and corrects the Phase 8.0 seed."),
 ev("namangan_davlatobod_2022","boundary_transfer","2022-09-14",2023,
    [("1714401","gaining"),("1714224","losing")],"secondary_report",
    "Senate decision 2022-09-14 (32nd plenary; act number not retrieved)",
    "http://kun.uz/news/2022/09/14/namangan-viloyatidagi-tuman-va-shaharlar-chegaralarini-ozgartirish-maqullandi",
    "472.2 ha transferred from To'raqo'rg'on district to Davlatobod district of Namangan city for the Yangi Namangan complex."),
]

# 14 flagged breaks from Phase 8.0 (population, >12% YoY in SIAT panel)
BREAKS = [
 ("1708220",2018,59200,74200,"explained","zomin_zarbdor_2017"),
 ("1710242",2023,436200,268600,"explained","kokdala_formation_2022"),
 ("1710245",2018,340800,224200,"explained","shahrisabz_city_2017"),
 ("1722215",2020,160700,106800,"explained","bandixon_reestablished_2019"),
 ("1726283",2021,285300,190200,"explained","yangihayot_formation_2020"),
 ("1726292",2022,113200,131300,"partial","yangihayot_formation_2020"),
 ("1727212",2018,137700,101000,"explained","ohangaron_city_2017"),
 ("1727237",2018,631100,219900,"explained","toshkent_district_2017"),
 ("1727253",2018,188700,149000,"explained","nurafshon_rename_2017"),
 ("1727259",2018,270400,205400,"explained","yangiyol_city_2017"),
 ("1733220",2021,252800,201400,"explained","tuproqqala_formation_2020"),
 ("1733226",2018,233200,152200,"explained","xiva_city_2017"),
 ("1735212",2020,90000,72800,"explained","bozatov_reestablished_2019"),
 ("1735236",2018,218600,146400,"explained","taxiatosh_formation_2017"),
]

def main():
    names = {d["soato_code"]: d["name_uz_lat"] for d in
             json.loads((root/"data/district_names.json").read_text())["districts"]}
    breaks = [{"soato_code": s, "year": y, "population_from": a, "population_to": b,
               "pct_change": round(100*(b-a)/a, 1), "status": st, "event_id": eid,
               "note_en": ("Phased formation/settlement after 2020 formation; no 2022 boundary act found — flagged, not fully explained."
                           if st == "partial" else "Explained by the linked administrative event; series flagged, never spliced.")}
              for s, y, a, b, st, eid in BREAKS]
    aliases = {}
    for e in EVENTS:
        for d in e["districts"]:
            if d["role"] == "renamed":
                aliases[d["soato_code"]] = {"former_name": e["former_name"],
                    "until_year": int(e["date"][:4]), "aliases": e["aliases"]}
    out = {"generated": "2026-12-22", "phase": "8.1",
      "status": "Events verified against official acts where freely accessible; confidence labelled per event. Legal date, statistical effect year and break year kept distinct. Series flagged, never spliced.",
      "confidence_levels": {"official_act": "lex.uz/president.uz act text or citation seen",
        "siat_note": "SIAT dataset metadata note", "secondary_report": "news/agency report of an act; act text not retrieved",
        "inferred_break": "detected in panel only"},
      "breaks_by_soato": {b["soato_code"]: [b["year"]] for b in breaks},
      "breaks": breaks, "aliases": aliases, "events": EVENTS}
    (root/"data/admin_crosswalk.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    # embed compact ADMIN into index.html
    html = (root/"index.html").read_text()
    admin = {"events": EVENTS, "breaks": breaks, "aliases": aliases}
    blob = "const ADMIN=" + json.dumps(admin, ensure_ascii=False, separators=(",", ":")) + ";\n"
    if "const ADMIN=" in html:
        html = re.sub(r"const ADMIN=\{.*?\};(?=\s*function drawAdmin)", blob.rstrip("\n"), html, flags=re.S)
    else:
        html = html.replace("function drawHist", blob + "function drawHist", 1)
    (root/"index.html").write_text(html)
    # docs
    lines = ["# Administrative history (Phase 8.1)", "",
      "District formations, mergers, renames and boundary transfers affecting",
      "2010–present series. Legal act date, statistical effect year (first SIAT",
      "panel year on new boundaries) and series-break year are distinct and are",
      "never conflated. Series are flagged, never spliced or back-cast.", "",
      "Confidence: `official_act` = lex.uz/president.uz act text or citation seen;",
      "`siat_note` = SIAT metadata note; `secondary_report` = news/agency report",
      "of an act whose text was not retrieved; `inferred_break` = panel detection",
      "only. Kökdala was legally established in **2022** (Senate SQ-503-IV,",
      "2022-03-17); 2023 is its first panel year — this corrects the 8.0 seed.", "",
      "| Date | Type | Districts (SOATO, role) | Effect | Confidence | Act / source |",
      "|---|---|---|---|---|---|"]
    for e in EVENTS:
        ds = "; ".join(f"{names.get(d['soato_code'], d['soato_code'])} ({d['soato_code']}, {d['role']})"
                       for d in e["districts"])
        lines.append(f"| {e['date']} | {e['type']} | {ds} | {e['effect_year']} | "
                     f"{e['confidence']} | {e['source_act']} — {e['source_url']} |")
    lines += ["", "## Flagged series breaks (population, >12% year-on-year)", "",
      "| District | Break year | Population | Change | Status | Event |",
      "|---|---|---|---|---|---|"]
    for b in breaks:
        lines.append(f"| {names.get(b['soato_code'], b['soato_code'])} ({b['soato_code']}) | {b['year']} | "
                     f"{b['population_from']:,} → {b['population_to']:,} | {b['pct_change']:+.1f}% | "
                     f"{b['status']} | {b['event_id']} |")
    lines += ["", "13 of 14 breaks are explained by a sourced event. Yangihayot 2022",
      "(+16.0%) is partial: phased formation/settlement after the 2020 formation;",
      "no 2022 boundary act was found, so it stays flagged without an invented cause.", "",
      "## Former names (search aliases)", ""]
    for code, a in aliases.items():
        lines.append(f"- {names.get(code, code)} ({code}): formerly {a['former_name']} "
                     f"until {a['until_year']}; aliases {', '.join(a['aliases'])}.")
    lines += ["", "## Gaps", "",
      "- Act texts/numbers not retrieved for secondary_report events (Zomin–Zarbdor",
      "  2017, Nurafshon rename, G'ozg'on, Namangan/Xonobod 2019, Bo'ston rename,",
      "  Tashkent expansion 2021, Ko'kdala, Namangan–Davlatobod 2022); lex.uz",
      "  canonical URLs still to be pinned down — none were guessed.",
      "- Taxiatosh official act not retrieved; SIAT note + secondary date used.",
      "- Smaller boundary transfers below the >12% population-break threshold and",
      "  pre-2010 history are not yet catalogued; absence of an event means no",
      "  recorded event in this crosswalk, not proof boundaries never changed.",
      "- Karakalpak former-name forms await native review, like district names.", ""]
    (root/"docs/ADMIN_HISTORY.md").write_text("\n".join(lines))
    from collections import Counter
    print("events", len(EVENTS), Counter(e["type"] for e in EVENTS),
          Counter(e["confidence"] for e in EVENTS))
    print("breaks", Counter(b["status"] for b in breaks), "aliases", len(aliases))

if __name__ == "__main__":
    main()
