import csv,json,re
from decimal import Decimal,InvalidOperation
from pathlib import Path
from collections import Counter
root=Path("build/siat_raw")
with open("data/SIAT_panel.csv",encoding="utf-8-sig",newline="") as f:
    codes={r["soato_code"] for r in csv.DictReader(f)}
assert len(codes)==206
report={}; records=[]
for p in sorted(root.glob("*.json")):
    if not p.stem.isdigit(): continue
    obj=json.loads(p.read_text(encoding="utf-8"),parse_float=Decimal)
    rows=obj[0]["data"]
    seen=set(); matched=set(); unmatched=set(); missing=0
    for row in rows:
        code=str(row["Code"]).strip()
        if code not in codes:
            unmatched.add(code);continue
        if code in seen: raise ValueError(f"Duplicate district {p.stem}/{code}")
        seen.add(code);matched.add(code)
        for year,val in row.items():
            if not re.fullmatch(r"(19|20)\d{2}",year): continue
            if val is None or str(val).strip() in ("","-","—","…"):
                missing+=1;continue
            try: v=Decimal(str(val).replace(",","."))
            except InvalidOperation: raise ValueError((p.stem,code,year,val))
            if not v.is_finite(): raise ValueError((p.stem,code,year,val))
            records.append((p.stem,code,year,str(v),row.get("Klassifikator","")))
    report[p.stem]={"matched":len(matched),"missing_codes":sorted(codes-matched),"other_source_codes":sorted(unmatched),"blank_cells":missing}
with open("build/siat_normalized.csv","w",encoding="utf-8",newline="") as f:
    w=csv.writer(f);w.writerow(["series_id","soato_code","year","raw_value","source_name"]);w.writerows(records)
Path("build/siat_normalization_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({"series":len(report),"observations":len(records),"coverage":{k:v["matched"] for k,v in report.items()}},ensure_ascii=False))
assert len(report)>=18
assert report["246"]["matched"]==206, "Population code correspondence unresolved"
