#!/usr/bin/env python3
"""Phase 12.0 research data centre: codebook, Excel workbook, manifest.

Generates (idempotently):
  data/codebook.csv / data/codebook.json   from data/indicator_registry.json
  data/ochiq_tuman.xlsx                    panel + context + codebook sheets
  data/data_manifest.json                  catalogue with sha256 + row counts
Run from repo root: python3 scripts/build_data_centre.py
Requires openpyxl for the workbook; without it the workbook is skipped and
the manifest records that honestly.
"""
import csv, hashlib, io, json, subprocess, zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
GENERATED = "2026-12-25"
SIAT_LIC = "Official aggregate statistics reusable with attribution — attribution only, not CC BY (LICENSE-DATA.md carve-outs; docs/DATA_POLICY.md)"
CCBY = "CC BY 4.0 with attribution to the source named"
DERIVED = "Compilation CC BY 4.0 (LICENSE-DATA.md) for Ochiq Tuman derived values; underlying source values keep their own terms (SIAT/IMRS attribution-only, not CC BY); cite Ochiq Tuman and the underlying source"

# id, names[uz,cy,en,ru,kaa], description(en), geography, files, source, licence, docs
DATASETS = [
 ("panel", ["Tuman paneli (asosiy jadval)","Туман панели (асосий жадвал)","District panel (main table)","Районная панель (основная таблица)","Rayon paneli (tiykarǵı keste)"],
  "One row per district-year: 54 SIAT district indicators, 2010-2026. Missing stays missing, never zero.",
  "district_measured", ["SIAT_panel.csv","SIAT_panel_long.csv.gz"], "SIAT — National Statistics Agency", SIAT_LIC, "docs/DATA_POLICY.md"),
 ("dictionary", ["Panel luğati","Панель луғати","Panel dictionary","Словарь панели","Panel sózligi"],
  "Panel column definitions and SIAT dataset codes.", "district_measured",
  ["SIAT_dictionary.csv"], "SIAT", SIAT_LIC, "docs/DATA_POLICY.md"),
 ("codebook", ["Körsatkiçlar kodeksi","Кўрсаткичлар кодекси","Indicator codebook","Кодекс показателей","Kórsetkishler kodeksi"],
  "All 135 registry indicators (75 district-measured, 6 grid-aggregated, 34 regional, 18 national, 2 point): labels and drafted formal definitions in five languages (Phase 13.1, native review pending), unit, polarity, spatial support, quality flag, calculation, coverage, source.",
  "mixed — see spatial_support per indicator", ["codebook.csv","codebook.json","indicator_registry.json"],
  "Oçiq Tuman registry", DERIVED, "docs/ROADMAP.md"),
 ("district_names", ["Tuman nomlari","Туман номлари","District names","Названия районов","Rayon atları"],
  "Official names for 206 districts in Uzbek Latin/Cyrillic, Russian, English; Karakalpak 0/206, left null, never invented.",
  "district_measured", ["district_names.json"], "SIAT classifier 307", SIAT_LIC, "docs/GAPS.md"),
 ("admin_crosswalk", ["Maʼmuriy tarix","Маъмурий тарих","Administrative history crosswalk","Административная история","Hákimshilik tariyxı"],
  "20 formation/boundary/rename/merger events since 2010 with legal-act date, statistical-effect year and confidence; 14 flagged series breaks.",
  "district_measured", ["admin_crosswalk.json"], "lex.uz / president.uz acts, SIAT notes, secondary reports (labelled)", DERIVED, "docs/ADMIN_HISTORY.md"),
 ("historical_context", ["Tarixiy milliy kontekst (1991–)","Тарихий миллий контекст (1991–)","Historical national context (1991–)","Исторический национальный контекст (1991–)","Tariyxıy milliy kontekst (1991–)"],
  "National population, births, deaths from 1991 as published (sparse points, no interpolation). District data honestly stops at 2010.",
  "national_context", ["historical_context.csv","historical_context.json"], "SIAT sections 4-5", SIAT_LIC, "docs/HISTORICAL_INVENTORY.md"),
 ("economy_context", ["Iqtisodiy hududiy kontekst","Иқтисодий ҳудудий контекст","Economy regional context","Экономический региональный контекст","Ekonomikalıq aymaq kontekstı"],
  "Regional GRP volume/growth and agriculture output per capita/growth 2010-2025. District GRP is not published and is never substituted.",
  "regional_context", ["economy_context.csv","economy_context.json"], "SIAT section 1", SIAT_LIC, "docs/SIAT_ECON_INVENTORY.md"),
 ("social_context", ["Ijtimoiy hududiy kontekst","Ижтимоий ҳудудий контекст","Social regional context","Социальный региональный контекст","Sociallıq aymaq kontekstı"],
  "12 regional series (preschool, schools, teachers, libraries, parks, pensions, poverty, income, crimes). Schools/teachers/preschool are regional-only in SIAT.",
  "regional_context", ["social_context.csv","social_context.json"], "SIAT section 2", SIAT_LIC, "docs/SIAT_SOCIAL_INVENTORY.md"),
 ("finance_context", ["Moliya konteksti","Молия контексти","Public finance context","Контекст государственных финансов","Finans kontekstı"],
  "Regional local-budget execution 2018+2023 (sparse as published) and national education/health expenditure 2016-2025. No district budget series passes admission; execution kept distinct from plans.",
  "regional_context + national_context", ["finance_context.csv","finance_context.json"],
  "Ministry of Economy and Finance (gov.uz/imv); SIAT 4774/4771", DERIVED, "docs/PUBLIC_FINANCE_INVENTORY.md"),
 ("openbudget_context", ["Oçiq byudjet konteksti","Очиқ бюджет контексти","Open Budget context","Контекст открытого бюджета","Ashıq byudjet kontekstı"],
  "National participatory-budgeting season aggregates 2023-1..2025-2 and regional allocated funds 2026-1. Secondary compilation, flagged; allocated is not executed; votes by season unpublished.",
  "national_context + regional_context", ["openbudget_context.csv","openbudget_context.json"],
  "Murtozaeva 2026 (CC BY 4.0) compilation of openbudget.uz portal statistics", CCBY, "docs/OPEN_BUDGET_INVENTORY.md"),
 ("environment_official", ["Rasmiy ekologik statistika","Расмий экологик статистика","Official environmental statistics","Официальная экологическая статистика","Rásmiy ekologiyalıq statistika"],
  "District housing amenities (sewage/gas/hot water/heating) plus regional emissions/protected areas/forest/waste and national water withdrawal, each at honest geography.",
  "district_measured + regional/national context", ["environment_official.csv","environment_official.json"],
  "SIAT section 3", SIAT_LIC, "docs/SIAT_ENV_INVENTORY.md"),
 ("environment_satellite", ["Sunʼiy yöldoş ekologik körsatkiçlari","Сунъий йўлдош экологик кўрсаткичлари","Satellite environmental indicators","Спутниковые экологические показатели","Jasalma joldas ekologiyalıq kórsetkishleri"],
  "Vegetation cover/change, summer land-surface temperature (177/205 groups), built-up share, climatic water deficit; modelled, with spread and coverage.",
  "district_aggregated_grid (205 groups, Namangan combined)", ["environment_satellite.csv","environment_satellite.json"],
  "Sentinel-2 / Landsat / GHSL / TerraClimate via Oçiq Mahalla layers", CCBY, "docs/ROADMAP.md"),
 ("pm25", ["PM2.5 taʼsiri 2015–2024","PM2.5 таъсири 2015–2024","PM2.5 exposure 2015-2024","Воздействие PM2.5 2015–2024","PM2.5 tásiri 2015–2024"],
  "Population-weighted annual PM2.5 exposure, ACAG V6.GL.03 satellite-derived, modelled. Not comparable with current Open-Meteo/CAMS values; never spliced.",
  "district_aggregated_grid (205 groups)", ["pm25_district_2015_2024.csv","pm25_district_2015_2024.json"],
  "ACAG V6.GL.03 via Oçiq Mahalla; GHSL GHS-POP 2025 weights (modelled)", CCBY, "docs/ROADMAP.md"),
 ("environment_dashboard", ["Ekologik panel maʼlumotlari","Экологик панель маълумотлари","Environmental dashboard data","Данные экологического дашборда","Ekologiyalıq panel maǵlıwmatları"],
  "Embedded copy of the 19 environmental indicators behind map.html sectors and small multiples.",
  "mixed — spatial support per indicator", ["environment_dashboard.json"], "See environment_official/satellite/pm25", DERIVED, "docs/THEMATIC_MAPS.md"),
 ("thematic_maps", ["Tematik xaritalar katalogi","Тематик хариталар каталоги","Thematic maps catalogue","Каталог тематических карт","Tematikalıq kartalar katalogı"],
  "114-indicator map catalogue: context series, composite, projection; panel series lazy-loaded from SIAT_panel.csv.",
  "mixed — spatial support per indicator", ["thematic_maps.json"], "See component datasets", DERIVED, "docs/THEMATIC_MAPS.md"),
 ("projections", ["Aholi prognozi 2027–2035","Аҳоли прогнози 2027–2035","Population projections 2027-2035","Прогноз населения 2027–2035","Xalıq prognozı 2027–2035"],
  "Trend projection, base 2026, low/central/high. Projection — not observed; assumptions and backtest published.",
  "district_measured (modelled projection)", ["population_projections.csv","population_projections.json"],
  "Derived from SIAT panel; UN WPP 2024 shown as context", DERIVED, "docs/PROJECTIONS.md"),
 ("inequality", ["Tumanlararo tengsizlik","Туманлараро тенгсизлик","Inter-district inequality","Межрайонное неравенство","Rayonlar ara teńsizlik"],
  "Gini/CV/Theil decomposition and convergence for 13 indicators by year, national and within-region. District inequality is not household inequality.",
  "derived from district_measured", ["inequality.csv","inequality.json"], "Derived from published panel", DERIVED, "docs/INEQUALITY.md"),
 ("benchmarking", ["Tuman taqqoslaş körsatkiçlari","Туман таққослаш кўрсаткичлари","District benchmarking","Бенчмаркинг районов","Rayon salıstırıw kórsetkishleri"],
  "Rank, percentile, region/national averages, index and peer-group median for 54 panel indicators at latest observed year.",
  "derived from district_measured", ["benchmarking.csv","benchmarking.json"], "Derived from published panel", DERIVED, "docs/BENCHMARKING.md"),
 ("composite", ["Kompozit rivojlaniş indeksi","Композит ривожланиш индекси","Composite development index","Композитный индекс развития","Kompozit rawajlanıw indeksi"],
  "17 components, 4 equal-weight domains (equal 25% weights, confirmed 2026-12-23), percentile normalisation, sensitivity rank ranges. Relative position, not welfare.",
  "derived from district_measured + district_aggregated_grid", ["composite.csv","composite.json","composite_sensitivity.csv","health_sensitivity.csv","health_sensitivity.json"],
  "Derived from published district data", DERIVED, "docs/COMPOSITE.md"),
 ("mahalla_index", ["Mahallalar indeksi","Маҳаллалар индекси","Mahalla index","Индекс махаллей","Máhálleler indeksi"],
  "9,471 mahallas in 205 district groups with Ochiq Mahalla profile URLs and modelled PM2.5/vegetation ranges. Boundaries predate 2025 mergers, not cadastral.",
  "point/profile index (205 groups, Namangan combined)", ["mahalla_index.csv","mahalla_index.json"],
  "Oçiq Mahalla boundary dataset", CCBY, "docs/MAHALLA_INTEGRATION.md"),
 ("boundaries", ["Tuman çegaralari (GeoJSON)","Туман чегаралари (GeoJSON)","District boundaries (GeoJSON)","Границы районов (GeoJSON)","Rayon shegaraları (GeoJSON)"],
  "205 research boundary groups: OpenStreetMap/HDX/pdlpad planar partition (docs/BOUNDARIES.md), simplified. Candidate, not official administrative boundaries.",
  "district_aggregated_grid geometry (205 groups)", ["district_maps.geojson"],
  "OpenStreetMap admin_level=6 (ODbL) + HDX COD-AB (CC BY-IGO) + pdlpad/SOATO (CC BY 4.0); see docs/BOUNDARIES.md", "ODbL + CC BY-IGO + CC BY 4.0", "docs/BOUNDARIES.md"),
 ("district_area", ["Tuman maydoni","Туман майдони","District area","Площадь районов","Rayon maydanı"],
  "District area derived from the research boundaries, generated in CI.",
  "derived from research boundaries", ["district_area.json"], "Derived from research boundary partition", "ODbL + CC BY-IGO + CC BY 4.0", "docs/BOUNDARIES.md"),
 ("workbook", ["Excel iş kitobi","Excel иш китоби","Excel workbook","Книга Excel","Excel jumıs kitabı"],
  "Panel, dictionary, codebook and context tables as Excel sheets with a README sheet (citation, licences, honest-geography rules). NOTE: the workbook is binary and cannot be pushed through the GitHub App; the deployed copy predates the 1.0.3 corrections until the CI regeneration line in docs/DATA_CENTRE.md is added to the Pages workflow (or the regenerated file is uploaded). The checksum below is the regenerated repository copy.",
  "mixed — see sheets", ["ochiq_tuman.xlsx"], "See component datasets", DERIVED, "docs/DATA_CENTRE.md"),
 ("imrs_rating", ["IMRS/HSE moslaşuv reytingi","IMRS/HSE мослашув рейтинги","IMRS/HSE adaptation rating","Рейтинг адаптации IMRS/HSE","IMRS/HSE iyiklesiw reytingi"],
  "IMRS/HSE Atlas (2026) p. 74: 22 units in the top 25% for three or more of five climate risks in at least one SSP scenario, ranks transcribed as printed (195-unit Atlas universe vs 206 districts here; absence does not mean low risk).",
  "district/city units of the Atlas (195), matched to SOATO where unambiguous; Tashkent city-wide",
  ["imrs_rating.json","imrs_rating.csv"],
  "IMRS/HSE Atlas (2026), p. 74; method pp. 7-10",
  "Transcribed with attribution to IMRS/HSE Atlas (2026) — attribution is not a licence; no CC BY claimed (LICENSE-DATA.md)",
  "docs/IMRS_RATING.md"),
 ("imrs_context", ["IMRS/HSE kontekst: aholi röyxati, toşqin, şahar uluşi","IMRS/HSE контекст: аҳоли рўйхати, тошқин, шаҳар улуши","IMRS/HSE context: census, flood losses, urban share","Контекст IMRS/HSE: перепись, ущерб от наводнений, доля городского населения","IMRS/HSE kontekst: xalıq dizimi, tasqın, qala úlesi"],
  "IMRS/HSE Atlas (2026) pp. 28, 52-54: preliminary 2026 census over 39m and IMRS 50m-by-2050 forecast beside this site's projection; expected average annual flood deaths/losses/affected by region (Country Risk Profile: Uzbekistan, CAREC 2022; totals 219 deaths, $398.6m); urban share by region as printed, with the Atlas 54.5% internal inconsistency stated. Regional/national context, never district values.",
  "regional_context (flood, urban) + national_context (census/forecast)",
  ["imrs_context.json","imrs_context.csv"],
  "IMRS/HSE Atlas (2026), pp. 28, 52-54; flood table via Country Risk Profile: Uzbekistan (CAREC, 2022)",
  "Transcribed with attribution to IMRS/HSE Atlas (2026) and CAREC (2022) — attribution is not a licence; no CC BY claimed (LICENSE-DATA.md)",
  "docs/IMRS_CONTEXT.md"),
 ("manifest", ["Maʼlumotlar manifesti","Маълумотлар манифести","Data manifest","Манифест данных","Maǵlıwmatlar manifesti"],
  "This catalogue as machine-readable JSON: files, sizes, sha256 checksums, row counts, licences, citation and static-file API patterns.",
  "metadata", ["data_manifest.json"], "Oçiq Tuman", DERIVED, "docs/DATA_CENTRE.md"),
]

DEPLOYED = {"SIAT_panel.csv","SIAT_panel_long.csv.gz","SIAT_dictionary.csv","district_area.json","district_maps.geojson",
 "indicator_registry.json","district_names.json","environment_dashboard.json",
 "environment_official.csv","environment_official.json","environment_satellite.csv",
 "environment_satellite.json","pm25_district_2015_2024.csv","pm25_district_2015_2024.json",
 "historical_context.csv","historical_context.json","admin_crosswalk.json",
 "economy_context.csv","economy_context.json","social_context.csv","social_context.json",
 "finance_context.csv","finance_context.json","openbudget_context.csv","openbudget_context.json",
 "population_projections.csv","population_projections.json","inequality.csv","inequality.json",
 "benchmarking.csv","benchmarking.json","composite.csv","composite.json","composite_sensitivity.csv","health_sensitivity.csv","health_sensitivity.json","thematic_maps.json",
 "mahalla_index.json","mahalla_index.csv","codebook.csv","codebook.json","data_manifest.json",
 "ochiq_tuman.xlsx","imrs_rating.json","imrs_rating.csv","imrs_context.json","imrs_context.csv"}
PENDING = []  # IMRS files deploy since a9bb17b (2026-12-25)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def git_date(rel):
    try:
        out = subprocess.run(["git","log","-1","--format=%cs","--",rel],cwd=ROOT,
                             capture_output=True,text=True,timeout=10).stdout.strip()
        return out or GENERATED
    except Exception: return GENERATED

def csv_info(p):
    with p.open(newline="",encoding="utf-8") as f:
        r = csv.reader(f); header = next(r, []); rows = list(r)
    years = []
    if "year" in header:
        i = header.index("year")
        years = sorted({int(x[i]) for x in rows if x[i].isdigit()})
    return len(rows), ([years[0],years[-1]] if years else None), header

def build_codebook():
    reg = json.loads((DATA/"indicator_registry.json").read_text(encoding="utf-8"))
    fields = ["indicator_id","theme","tier","spatial_support","unit","polarity","quality_flag",
      "label_uz","label_cy","label_en","label_ru","label_kaa","definition_uz","definition_cy","definition_en","definition_ru","definition_kaa","definition_status",
      "calculation","source","source_urls","licence","coverage_districts","coverage_observations",
      "years_from","years_to","update_frequency","update_path"]
    rows = []
    for ind in reg["indicators"]:
        cov = ind.get("coverage") or {}; yrs = cov.get("years") or [None,None]
        lab = ind.get("labels") or {}
        rows.append({"indicator_id":ind["indicator_id"],"theme":ind.get("theme"),"tier":ind.get("tier"),
          "spatial_support":ind.get("spatial_support"),"unit":ind.get("unit"),"polarity":ind.get("polarity"),
          "quality_flag":ind.get("quality_flag"),"label_uz":lab.get("uz-Latn"),"label_cy":lab.get("uz-Cyrl"),
          "label_en":lab.get("en"),"label_ru":lab.get("ru"),"label_kaa":lab.get("kaa"),
          "definition_uz":(ind.get("definition") or {}).get("uz-Latn"),
          "definition_cy":(ind.get("definition") or {}).get("uz-Cyrl"),
          "definition_en":(ind.get("definition") or {}).get("en"),
          "definition_ru":(ind.get("definition") or {}).get("ru"),
          "definition_kaa":(ind.get("definition") or {}).get("kaa"),
          "definition_status":ind.get("definition_status"),
          "calculation":ind.get("calculation"),"source":ind.get("source"),
          "source_urls":"; ".join(ind.get("source_urls") or []),"licence":ind.get("licence"),
          "coverage_districts":cov.get("districts_with_data"),"coverage_observations":cov.get("observations"),
          "years_from":yrs[0] if yrs else None,"years_to":yrs[-1] if len(yrs)>1 else None,
          "update_frequency":ind.get("update_frequency"),"update_path":ind.get("update_path")})
    with (DATA/"codebook.csv").open("w",newline="",encoding="utf-8") as f:
        w = csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    (DATA/"codebook.json").write_text(json.dumps(
      {"generated":GENERATED,"indicators":len(rows),
       "definition_status_note":"Formal definitions drafted in five languages from registry fields (Phase 13.1, scripts/build_definitions.py); native review pending, Karakalpak especially; source methodological definitions not yet reproduced for official series.",
       "codebook":rows},ensure_ascii=False,indent=1,sort_keys=True)+"\n",encoding="utf-8")
    return rows

def add_csv_sheet(wb, title, path, limit=None):
    ws = wb.create_sheet(title[:31])
    with path.open(newline="",encoding="utf-8") as f:
        for i,row in enumerate(csv.reader(f)):
            if limit and i>limit: break
            ws.append([_num(c) for c in row])
    ws.freeze_panes = "A2"
    if ws.max_column: ws.auto_filter.ref = ws.dimensions
    return ws
def _num(c):
    try:
        v=float(c); return int(v) if v==int(v) and abs(v)<1e15 else v
    except Exception: return c

def build_workbook():
    try: import openpyxl
    except ImportError: return False
    wb = openpyxl.Workbook(); ws = wb.active; ws.title="README"
    lines = ["Ochiq Tuman — district-level data for Uzbekistan",
      "Live site: https://sobirbe.github.io/ochiq-tuman/  Repository: https://github.com/Sobirbe/ochiq-tuman",
      f"Workbook generated {GENERATED} by scripts/build_data_centre.py (Phase 12.0).",
      "Cite: Ochiq Tuman project (2026). District-level data for Uzbekistan. https://sobirbe.github.io/ochiq-tuman/ — and cite the underlying source named in the codebook for every indicator used.",
      "Rules: missing stays missing, never zero. Regional/national context is never a district value. Nominal values are current prices. Projections are not observed data. Composite domains carry equal 25% weights.",
      "Licences: data compilation CC BY 4.0 (LICENSE-DATA.md), code MIT (LICENSE), boundary GeoJSON ODbL; SIAT official aggregates reusable with attribution (docs/DATA_POLICY.md); see codebook sheet per indicator.",
      "Sheets: codebook (135 indicators), panel (district-year), dictionary, economy/social/finance/openbudget/historical context, composite. Full catalogue: data/data_manifest.json."]
    for i,t in enumerate(lines,1): ws.cell(row=i,column=1,value=t)
    ws.column_dimensions["A"].width=150
    add_csv_sheet(wb,"codebook",DATA/"codebook.csv")
    add_csv_sheet(wb,"panel",DATA/"SIAT_panel.csv")
    add_csv_sheet(wb,"dictionary",DATA/"SIAT_dictionary.csv")
    for name in ["economy_context","social_context","finance_context","openbudget_context","historical_context","composite"]:
        add_csv_sheet(wb,name,DATA/f"{name}.csv")
    wb.properties.creator="Oçiq Tuman"; wb.properties.title="Ochiq Tuman district data"
    wb.properties.created=datetime(2026,12,23); wb.properties.modified=datetime(2026,12,23)
    buf=io.BytesIO(); wb.save(buf)
    # deterministic zip: fixed timestamps + sorted entries
    src=zipfile.ZipFile(io.BytesIO(buf.getvalue())); out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for name in sorted(src.namelist()):
            info=zipfile.ZipInfo(name,date_time=(2026,12,23,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED; info.external_attr=0o600<<16
            blob=src.read(name)
            if name=="docProps/core.xml":  # openpyxl stamps modified=now on save
                import re as _re
                blob=_re.sub(rb"(<dcterms:modified[^>]*>)[^<]+",rb"\g<1>2026-12-23T00:00:00Z",blob)
            z.writestr(info,blob)
    (DATA/"ochiq_tuman.xlsx").write_bytes(out.getvalue())
    return True

def main():
    codebook = build_codebook()
    workbook_ok = build_workbook()
    datasets=[]
    for did,names,desc,geo,files,source,lic,docs in DATASETS:
        finfo=[]; rows=None; years=None
        for fn in files:
            p=DATA/fn; entry={"path":f"data/{fn}","format":fn.rsplit(".",1)[-1],
              "deployed_as_file":fn in DEPLOYED,
              "generated_in_ci":fn in ("district_maps.geojson","district_area.json")}
            if p.exists():
                # The manifest cannot checksum/size itself verifiably:
                # both are null with an explicit note, never stale.
                entry["bytes"]=None if fn=="data_manifest.json" else p.stat().st_size
                entry["sha256"]=None if fn=="data_manifest.json" else sha(p)
                if fn=="data_manifest.json":
                    entry["note"]=("Self-reference: size and sha256 are "
                      "intentionally null (a file cannot carry its own "
                      "verifiable checksum); verify other files against "
                      "their entries.")
                if fn.endswith(".csv"):
                    r,y,_=csv_info(p); rows=r if rows is None else rows
                    years=y or years; entry["rows"]=r
                entry["updated"]=git_date(f"data/{fn}")
            else:
                entry.update({"bytes":None,"sha256":None,"updated":None,
                  "note":"Generated in CI and deployed as data/district_maps.geojson / district_area.json; not in the repository, so no local checksum."})
            finfo.append(entry)
        datasets.append({"dataset_id":did,
          "names":{"uz":names[0],"cy":names[1],"en":names[2],"ru":names[3],"kaa":names[4]},
          "description_en":desc,"geography":geo,"years":years,"rows":rows,
          "files":finfo,"source":source,"licence":lic,
          "documentation":("https://github.com/Sobirbe/ochiq-tuman/blob/main/"
                           + docs if docs.startswith("docs/") else docs)})
    manifest={"schema_version":1,"generated":GENERATED,"phase":"12.0",
      "title":"Ochiq Tuman research data centre manifest",
      "site":"https://sobirbe.github.io/ochiq-tuman/","repository":"https://github.com/Sobirbe/ochiq-tuman",
      "district_universe":206,"indicators":len(codebook),"datasets":datasets,
      "licence":"Data compilation CC BY 4.0 with carve-outs (LICENSE-DATA.md): SIAT and IMRS/CAREC underlying values attribution-only, not CC BY; code MIT (LICENSE); boundary GeoJSON ODbL derivative; underlying source terms per dataset below",
      "version":"1.1.0",
      "excluded":[],
      "citation":"Ochiq Tuman project (2026). District-level data for Uzbekistan. https://sobirbe.github.io/ochiq-tuman/ (accessed YYYY-MM-DD). Cite also the underlying source named in the codebook for every indicator used (SIAT/National Statistics Agency for official statistics; ACAG, Sentinel-2/Landsat/GHSL/TerraClimate via Ochiq Mahalla for modelled layers; OpenStreetMap/HDX/pdlpad for research boundaries).",
      "api":{"kind":"static files (no server API)","patterns":[
        "https://sobirbe.github.io/ochiq-tuman/data/<file> — every deployed catalogue file",
        "https://sobirbe.github.io/ochiq-tuman/?soato=<SOATO>&lang=<uz|cy|en|ru|kaa> — district profile deep link",
        "https://sobirbe.github.io/ochiq-tuman/map.html?indicator=<id>&soato=<SOATO>&year=<YYYY>&lang=<lang> — thematic map deep link",
        "https://raw.githubusercontent.com/Sobirbe/ochiq-tuman/main/data/<file> — repository copy (all catalogue files)"]},
      "changelog_summary":[
        "7.0-7.3 environmental programme (PM2.5 2015-2024, official amenities, satellite layers, dashboard)",
        "8.0-8.3 historical context from 1991, administrative history, economic and social indicators (registry 92)",
        "9.0-9.1 public finance and Open Budget context, honest-geography (registry 108)",
        "10.0-10.3 projections, inequality, benchmarking, composite index (registry 128)",
        "11.0-11.1 thematic maps (114 indicators) and Ochiq Mahalla integration (registry 129)",
        "12.0 research data centre: catalogue, codebook, Excel workbook, manifest with checksums",
        "13.1 language quality: drafted five-language definitions for all 129 indicators, glossary, translation proofread (native review pending)",
        "1.0.3 data corrections (docs/DATA_CORRECTIONS.md); IMRS/HSE Atlas series registered, registry 135 with honest spatial-support breakdown"],
      "workbook_generated":workbook_ok,
      "workflow_pending_cp":PENDING,
      "workflow_note":"Every catalogue file deploys as a file under /data/ (IMRS files since a9bb17b, 2026-12-25; local pages.yml reconciled with the live deploy). The internal SIAT_long.csv working file is not published and is not listed as a download. Workbook regeneration in CI is pending the workflow lines in docs/DATA_CENTRE.md."}
    (DATA/"data_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=1,sort_keys=True)+"\n",encoding="utf-8")
    print(f"codebook {len(codebook)} indicators; workbook {'ok' if workbook_ok else 'SKIPPED (no openpyxl)'}; "
          f"manifest {len(datasets)} datasets, {len(PENDING)} pending workflow cp files")

if __name__=="__main__": main()
