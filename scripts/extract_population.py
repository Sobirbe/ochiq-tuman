import csv,json,re,unicodedata,urllib.request,hashlib
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from probe_population import Tables
url="https://siat.stat.uz/data/246/"
out=Path("build");out.mkdir(exist_ok=True)
def norm(s):
    return re.sub(r"\s+"," ",unicodedata.normalize("NFKC",s).casefold().translate(str.maketrans({"‘":"'","’":"'","ʻ":"'","ʼ":"'","\u0060":"'"}))).strip()
with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=60) as r:
    raw=r.read(16*1024*1024+1)
if len(raw)>16*1024*1024: raise ValueError("Oversized response")
(out/"siat_246.html").write_bytes(raw)
p=Tables();p.feed(raw.decode("utf-8"))
headers=[r for r in p.rows if r and r[0]=="Kesim" and "2010" in r]
assert len(headers)==1
header=headers[0]; years=[(i,int(v)) for i,v in enumerate(header) if re.fullmatch(r"20\d{2}",v)]
source=defaultdict(list)
for r in p.rows:
    if len(r)==len(header) and r!=header: source[norm(r[0])].append(r)
districts=defaultdict(set); baseline={}
with open("data/SIAT_panel.csv",encoding="utf-8-sig",newline="") as f:
    for r in csv.DictReader(f):
        districts[norm(r["district_name_uz_lat"])].add(r["soato_code"])
        baseline[(r["soato_code"],int(r["year"]))]=r["population"]
report={"source":url,"sha256":hashlib.sha256(raw).hexdigest(),"matching":"unique normalized name only; provisional, not official SOATO verification","matched":[],"unresolved":[],"differences":[],"zero_or_blank":[]}
candidates=[]
for name,codes in sorted(districts.items()):
    rows=source.get(name,[])
    if len(codes)!=1 or len(rows)!=1:
        report["unresolved"].append({"name":name,"codes":sorted(codes),"source_matches":len(rows)});continue
    code=next(iter(codes));report["matched"].append(code)
    for i,year in years:
        raw_value=rows[0][i].strip().replace(" ","").replace("\u00a0","").replace(",",".")
        if not raw_value or raw_value in ("-","—","…"):
            report["zero_or_blank"].append([code,year,raw_value]);continue
        value=Decimal(raw_value)*1000
        if not value.is_finite() or value<0 or value!=value.to_integral_value(): raise ValueError((code,year,raw_value))
        if value==0:
            report["zero_or_blank"].append([code,year,raw_value]);continue
        old=baseline.get((code,year),"")
        candidates.append([code,year,str(int(value)),old])
        if not old or Decimal(old)!=value: report["differences"].append([code,year,old,str(int(value))])
with (out/"population_candidates.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f);w.writerow(["soato_code_provisional","year","population_people","baseline"]);w.writerows(candidates)
report["counts"]={"baseline_units":len({c for codes in districts.values() for c in codes}),"matched_units":len(set(report["matched"])),"candidate_observations":len(candidates),"differences":len(report["differences"]),"unresolved_names":len(report["unresolved"])}
(out/"population_coverage.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(report["counts"])
assert report["counts"]["baseline_units"]==206
assert candidates
