import json,csv,re
from pathlib import Path
root=Path("build/siat_raw")
required={"223","238","239","246","256","259","500","567","1191","1362","1432","1875","2631","2706","2837","2838","2846","3414"}
def describe(x,depth=0):
    if depth>=4: return type(x).__name__
    if isinstance(x,list): return {"length":len(x),"first":describe(x[0],depth+1) if x else None}
    if isinstance(x,dict): return {k:describe(v,depth+1) for k,v in list(x.items())[:40]}
    return {"type":type(x).__name__,"sample":str(x)[:120]}
report={"required":sorted(required),"missing":sorted(required-{p.stem for p in root.glob("*.json")}),"schemas":{}}
for p in sorted(root.glob("*.json")):
    if p.stem.isdigit():
        report["schemas"][p.stem]=describe(json.loads(p.read_text(encoding="utf-8")))
Path("build/siat_schema_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False))
if report["missing"]: raise SystemExit(1)
