#!/usr/bin/env python3
"""Build the Karakalpak native-review pack.

Collects every Karakalpak string the site publishes — interface rows
(language.js), static-page strings, data-centre dataset names, research-tool
strings embedded in index.html, indicator labels + definitions (registry),
the glossary, and the 206 district + 14 region names (Karakalpak blank,
never invented) — into checkable CSVs under docs/karakalpak-review/ and,
with --workbook PATH, a formatted .xlsx for a native reviewer.

Rows containing terms flagged uncertain in docs/LANGUAGE_QA.md sort first
(priority=1) in every sheet. Regenerate after any string change; reviewer
corrections go in the correction/status columns of the workbook copy, then
back into language.js / registry / district_names.json by hand.
"""
import argparse, csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "karakalpak-review"

# Terms docs/LANGUAGE_QA.md flags for native review (Karakalpak section).
UNCERTAIN = ["qálewli", "izertlew quraları", "sıpatlaw statistikası",
             "járiyalanǵan", "korrelyaciyanı úyreniw", "procentil", "domen",
             "kodeks", "panel", "reyting", "scenariy", "keńislik qamtıwı",
             "tayanısh noqat", "orınbasar"]


def flag(kaa):
    hits = [t for t in UNCERTAIN if t in (kaa or "").lower()]
    return (1, "; ".join(hits)) if hits else (2, "")


def interface_rows():
    s = (ROOT / "language.js").read_text(encoding="utf-8")
    rows = []
    for m in re.finditer(r'\[((?:\"(?:[^\"\\]|\\.)*\"\s*,?\s*){6})\]', s):
        try:
            r = json.loads("[" + m.group(1) + "]")
        except json.JSONDecodeError:
            continue
        rows.append(dict(source="language.js", key=r[0], uz=r[1], uz_cyrl=r[2],
                         en=r[3], ru=r[4], kaa=r[5]))
    # Static-page strings (scripts/build_static_pages.py L dict).
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_static_pages as sp
    for k in sp.L["kaa"]:
        rows.append(dict(source="static_pages", key=f"static:{k}",
                         uz=sp.L["uz"][k], uz_cyrl=sp.L["uzc"][k],
                         en=sp.L["en"][k], ru=sp.L["ru"][k], kaa=sp.L["kaa"][k]))
    # Data-centre dataset names (data/data_manifest.json).
    man = json.loads((ROOT / "data/data_manifest.json").read_text(encoding="utf-8"))
    for d in man["datasets"]:
        n = d["names"]
        rows.append(dict(source="data_centre", key=f"dataset:{d['dataset_id']}",
                         uz=n["uz"], uz_cyrl=n["cy"], en=n["en"], ru=n["ru"],
                         kaa=n["kaa"]))
    # Research-tool strings embedded in index.html (kaa:{...} dict).
    idx = (ROOT / "index.html").read_text(encoding="utf-8")
    m = re.search(r'\bkaa:\{loading:.*?\}\};', idx, re.S)
    if m:
        for k, v in re.findall(r'(\w+):"((?:[^"\\]|\\.)*)"', m.group(0)):
            rows.append(dict(source="research_tools", key=f"tools:{k}", uz="",
                             uz_cyrl="", en="", ru="",
                             kaa=json.loads(f'"{v}"')))
    for r in rows:
        r["priority"], r["uncertain_terms"] = flag(r["kaa"])
        r["correction"] = r["status"] = r["reviewer_note"] = ""
    rows.sort(key=lambda r: (r["priority"], r["source"], r["key"].lower()))
    return rows


def indicator_rows():
    reg = json.loads((ROOT / "data/indicator_registry.json").read_text(encoding="utf-8"))
    rows = []
    for ind in reg["indicators"]:
        lab, dfn = ind["labels"], ind.get("definition", {})
        kaa = lab.get("kaa", "")
        # Priority from the label; definition hits listed but not prioritised
        # (kodeks/panel occur in nearly every definition).
        p, _ = flag(kaa)
        _, hits = flag(kaa + " " + dfn.get("kaa", ""))
        rows.append(dict(priority=p, uncertain_terms=hits,
                         indicator_id=ind["indicator_id"], theme=ind["theme"],
                         unit=ind["unit"], label_uz=lab.get("uz-Latn", ""),
                         label_ru=lab.get("ru", ""), label_en=lab.get("en", ""),
                         label_kaa=kaa, label_correction="",
                         definition_uz=dfn.get("uz-Latn", ""),
                         definition_ru=dfn.get("ru", ""),
                         definition_en=dfn.get("en", ""),
                         definition_kaa=dfn.get("kaa", ""),
                         definition_correction="", status="", reviewer_note=""))
    rows.sort(key=lambda r: (r["priority"], r["indicator_id"]))
    return rows


def glossary_rows():
    rows = []
    for line in (ROOT / "docs/GLOSSARY.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 6 and cells[0] not in ("Concept", "---"):
            p, hits = flag(cells[3])
            rows.append(dict(priority=p, uncertain_terms=hits, concept=cells[0],
                             uz=cells[1], uz_cyrl=cells[2], kaa=cells[3],
                             ru=cells[4], en=cells[5], correction="",
                             status="", reviewer_note=""))
    rows.sort(key=lambda r: (r["priority"], r["concept"]))
    return rows


def name_rows():
    d = json.loads((ROOT / "data/district_names.json").read_text(encoding="utf-8"))
    regions = {r["code"]: r for r in d["regions"]}
    rows = [dict(type="region", soato_code=r["code"], region_uz="",
                 name_uz=r["name_uz_lat"], name_uz_cyrl=r["name_uz_cyrl"],
                 name_ru=r["name_ru"], name_en=r["name_en"],
                 name_kaa_lat=r["name_kaa_lat"] or "",
                 name_kaa_cyrl=r["name_kaa_cyrl"] or "",
                 status="", reviewer_note="") for r in d["regions"]]
    rows += [dict(type="district", soato_code=x["soato_code"],
                  region_uz=regions[x["region_code"]]["name_uz_lat"],
                  name_uz=x["name_uz_lat"], name_uz_cyrl=x["name_uz_cyrl"],
                  name_ru=x["name_ru"], name_en=x["name_en"],
                  name_kaa_lat=x["name_kaa_lat"] or "",
                  name_kaa_cyrl=x["name_kaa_cyrl"] or "",
                  status="", reviewer_note="") for x in d["districts"]]
    return rows


INSTRUCTIONS = [
    ("Ochiq Tuman — Qaraqalpaqsha matnlarni tekshirish",
     "Bu fayl Ochiq Tuman saytidagi barcha qoraqalpoqcha matnlarni o‘z ichiga oladi. "
     "Ular hali ona tili mutaxassisi tomonidan tekshirilmagan. Iltimos, har bir qatorda "
     "qoraqalpoqcha matnni o‘qing: to‘g‘ri bo‘lsa status ustuniga OK yozing, xato bo‘lsa "
     "tuzatilgan variantni correction ustuniga yozing. priority=1 qatorlar — eng shubhali "
     "atamalar, avval shularni tekshiring. District names varag‘ida tuman nomlarining "
     "qoraqalpoqcha shaklini yozing (lotin va, iloji bo‘lsa, kirill). {placeholder} "
     "belgilarini o‘zgartirmang. Qoraqalpoq lotin harflari: Áá Ǵǵ Íı Ńń Óó Úú."),
    ("Ochiq Tuman — проверка текстов на каракалпакском",
     "Этот файл содержит все каракалпакские тексты сайта Ochiq Tuman. Они ещё не проверены "
     "носителем языка. Пожалуйста, прочитайте каракалпакский текст в каждой строке: если "
     "верно — напишите OK в столбце status, если нет — исправленный вариант в столбце "
     "correction. Строки priority=1 — самые сомнительные термины, начните с них. На листе "
     "District names впишите каракалпакские названия районов (латиницей и, если можно, "
     "кириллицей). Не меняйте метки {placeholder}. Каракалпакские латинские буквы: "
     "Áá Ǵǵ Íı Ńń Óó Úú."),
    ("Ochiq Tuman — Karakalpak text review",
     "This file contains every Karakalpak text on the Ochiq Tuman site. None has been "
     "native-reviewed yet. Please read the Karakalpak text in each row: if correct, write "
     "OK in the status column; if not, write the corrected version in the correction "
     "column. Rows with priority=1 contain the most uncertain terms — check those first. "
     "On the District names sheet, fill in the Karakalpak district names (Latin, and "
     "Cyrillic if possible). Do not change {placeholder} markers. Karakalpak Latin "
     "letters: Áá Ǵǵ Íı Ńń Óó Úú."),
]


def write_csv(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)


def workbook(path, sheets, counts):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active; ws.title = "Instructions"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.column_dimensions["A"].width = 110
    r = 1
    for title, body in INSTRUCTIONS:
        ws.cell(r, 1, title).font = Font(bold=True, size=14); r += 1
        c = ws.cell(r, 1, body); c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 90; r += 2
    ws.cell(r, 1, "Counts / Soni / Количество: " +
            ", ".join(f"{k} {v}" for k, v in counts.items())).font = Font(italic=True)
    head_fill = PatternFill("solid", fgColor="D9E2EC")
    pri_fill = PatternFill("solid", fgColor="FFF3CD")
    for title, rows in sheets:
        ws = wb.create_sheet(title)
        cols = list(rows[0].keys())
        for j, col in enumerate(cols, 1):
            c = ws.cell(1, j, col); c.font = Font(bold=True); c.fill = head_fill
            ws.column_dimensions[get_column_letter(j)].width = min(
                60, max(14, max(len(str(x[col])) for x in rows[:200]) + 2))
        for i, row in enumerate(rows, 2):
            for j, col in enumerate(cols, 1):
                c = ws.cell(i, j, row[col])
                c.alignment = Alignment(wrap_text=True, vertical="top")
                if row.get("priority") == 1:
                    c.fill = pri_fill
            ws.row_dimensions[i].height = 30
        ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
        if "status" in cols:
            dv = DataValidation(type="list", formula1='"OK,corrected,unsure"',
                                allow_blank=True)
            ws.add_data_validation(dv)
            col = get_column_letter(cols.index("status") + 1)
            dv.add(f"{col}2:{col}{len(rows) + 1}")
    wb.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workbook", help="also write .xlsx to this path")
    a = ap.parse_args()
    iface, inds, gloss, names = (interface_rows(), indicator_rows(),
                                 glossary_rows(), name_rows())
    write_csv("interface.csv", iface); write_csv("indicators.csv", inds)
    write_csv("glossary.csv", gloss); write_csv("district_names.csv", names)
    counts = {
        "interface rows": len(iface),
        "interface priority-1": sum(r["priority"] == 1 for r in iface),
        "indicators": len(inds),
        "indicators priority-1": sum(r["priority"] == 1 for r in inds),
        "glossary concepts": len(gloss),
        "glossary priority-1": sum(r["priority"] == 1 for r in gloss),
        "district names": sum(r["type"] == "district" for r in names),
        "region names": sum(r["type"] == "region" for r in names),
        "kaa names filled": sum(bool(r["name_kaa_lat"]) for r in names),
    }
    (OUT / "README.md").write_text(
        "# Karakalpak native-review pack\n\nGenerated by "
        "`scripts/build_karakalpak_review.py` — do not hand-edit the CSVs.\n\n"
        "Every Karakalpak string the site publishes, for native review: "
        "`interface.csv` (language.js rows + static-page, data-centre and "
        "research-tool strings), `indicators.csv` (129 labels + definitions), "
        "`glossary.csv`, `district_names.csv` (206 districts + 14 regions, "
        "Karakalpak blank — never invented). Rows with `priority=1` contain "
        "terms flagged uncertain in `docs/LANGUAGE_QA.md` and sort first.\n\n"
        "Reviewer workflow: work in the .xlsx copy (Instructions sheet, "
        "uz/ru/en), fill `correction`/`status`, return it; corrections are "
        "then applied to `language.js`, the registry and "
        "`data/district_names.json`, and this pack regenerated.\n\nCounts at "
        "generation: " + ", ".join(f"{k} {v}" for k, v in counts.items()) + ".\n",
        encoding="utf-8")
    if a.workbook:
        workbook(a.workbook, [("Interface", iface), ("Indicators", inds),
                              ("Glossary", gloss), ("District names", names)],
                 counts)
    print(json.dumps(counts, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
