import csv,json
from decimal import Decimal as D
from pathlib import Path
from collections import defaultdict,Counter
raw=defaultdict(dict)
with open("build/siat_normalized.csv",encoding="utf-8",newline="") as f:
    for r in csv.DictReader(f):
        key=(r["soato_code"],int(r["year"]))
        i=int(r["series_id"])
        if i in raw[key]: raise ValueError(("duplicate",key,i))
        raw[key][i]=D(r["raw_value"])
formulas={
"population":lambda x:1000*x[246],
"births_rate":lambda x:x[223]/x[246],
"net_migration":lambda x:(x[238]-x[239])/x[246],
"age65_share":lambda x:D("0.1")*x[1191]/x[246],
"kids_3_5":lambda x:x[2838],
"kids_7_13":lambda x:x[2837],
"unemployment":lambda x:x[1875],
"employed":lambda x:1000*x[567],
"wage":lambda x:x[500],
"enterprises_rate":lambda x:x[256]/x[246],
"new_firms_rate":lambda x:x[259]/x[246],
"doctors_rate":lambda x:10*x[2846]/x[246],
"beds_rate":lambda x:10000*x[1432]/x[246],
"outpatient":lambda x:x[1362],
"water_share":lambda x:x[2631],
"retail_pc":lambda x:1000*x[2706],
"services_pc":lambda x:1000*x[3414]}
baseline={}
with open("data/SIAT_long.csv",encoding="utf-8-sig",newline="") as f:
    for r in csv.DictReader(f):
        k=(r["soato_code"],int(r["year"]),r["indicator_id"])
        if k in baseline: raise ValueError(("duplicate baseline",k))
        baseline[k]=D(r["value"])
counts=defaultdict(Counter);seen=set()
with open("build/siat_recalculated.csv","w",encoding="utf-8",newline="") as f:
    w=csv.writer(f);w.writerow(["soato_code","year","indicator_id","candidate","baseline","status"])
    for (code,year),x in sorted(raw.items()):
        for i,fn in formulas.items():
            k=(code,year,i);old=baseline.get(k)
            try: v=fn(x)
            except (KeyError,ZeroDivisionError):
                counts[i]["unavailable"]+=1;continue
            if x.get(246,D(0))<=0:
                counts[i]["population_unconfirmed"]+=1;continue
            if not v.is_finite(): raise ValueError(k)
            seen.add(k)
            status="new" if old is None else "exact" if v==old else "rounding_compatible" if abs(v-old)<=D(5).scaleb(old.as_tuple().exponent-1) else "different"
            counts[i][status]+=1
            w.writerow([code,year,i,str(v),str(old) if old is not None else "",status])
for k in baseline.keys()-seen: counts[k[2]]["baseline_not_reproduced"]+=1
report={"method":"reproduce existing dictionary formulas, not independent unit certification","review_required":["beds_rate source units","age65_share source units","zero placeholders and historical administrative coverage"],"counts":{k:dict(v) for k,v in counts.items()}}
Path("build/siat_recalculation_report.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report))
assert set(counts)==set(formulas)
