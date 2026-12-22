import csv, json, hashlib, urllib.request
from pathlib import Path
from html.parser import HTMLParser
from decimal import Decimal
class Tables(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows=[]; self.row=None; self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=="tr": self.row=[]
        if tag in ("td","th") and self.row is not None: self.cell=[]
    def handle_data(self,data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("td","th") and self.cell is not None:
            self.row.append("".join(self.cell).strip()); self.cell=None
        if tag=="tr" and self.row is not None:
            self.rows.append(self.row); self.row=None
def main():
    url="https://siat.stat.uz/data/246/"
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=60) as r: raw=r.read(16*1024*1024+1)
    if len(raw)>16*1024*1024: raise ValueError("Oversized response")
    p=Tables(); p.feed(raw.decode("utf-8"))
    print("Parsed rows:",len(p.rows),"sample:",repr(p.rows[:5])[:2000])
    headers=[r for r in p.rows if "2010" in r and "2026" in r]
    if len(headers)!=1: raise ValueError("Unexpected year header")
    header=headers[0]; idx=header.index("2010")
    matches=[r for r in p.rows if len(r)==len(header) and r[0]=="Nukus shahri"]
    if len(matches)!=1: raise ValueError("Population reference row missing or ambiguous")
    value=Decimal(matches[0][idx].replace("\u00a0","").replace(" ","").replace(",","."))*1000
    with open("data/SIAT_long.csv",encoding="utf-8-sig") as f:
        baseline=[r for r in csv.DictReader(f) if r["soato_code"]=="1735401" and r["year"]=="2010" and r["indicator_id"]=="population"]
    assert len(baseline)==1
    out=Path("build");out.mkdir(exist_ok=True)
    (out/"siat_246.html").write_bytes(raw)
    report={"source":url,"sha256":hashlib.sha256(raw).hexdigest(),"source_rows":len(p.rows),"reference_value":str(value),"baseline_value":baseline[0]["value"],"match":value==Decimal(baseline[0]["value"]),"mode":"single reference probe; no updates"}
    (out/"population_probe.json").write_text(json.dumps(report,indent=2))
    print(report)
    assert report["match"]
    

if __name__=="__main__":
    import traceback
    try:
        main()
    except Exception as e:
        out=Path("build");out.mkdir(exist_ok=True)
        (out/"population_probe.json").write_text(json.dumps({"status":"failed","error":str(e),"traceback":traceback.format_exc()},indent=2))
        raise
