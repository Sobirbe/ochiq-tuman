import csv,io,json,hashlib,urllib.request
from pathlib import Path
out=Path("build");out.mkdir(exist_ok=True)
report={}
for fmt in ("csv","json"):
    url=f"https://api.siat.stat.uz/sdmx/246/table/download/?download_format={fmt}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Ochiq Tuman research/1.0"}),timeout=60) as r:
            raw=r.read(32*1024*1024+1); final=r.geturl(); mime=r.headers.get("Content-Type")
        if len(raw)>32*1024*1024: raise ValueError("oversized export")
        if not final.startswith("https://"): raise ValueError("insecure redirect")
        (out/f"siat_246.{fmt}").write_bytes(raw)
        if fmt=="json":
            obj=json.loads(raw); sample=str(obj)[:2500]
        else:
            decoded=raw.decode("utf-8-sig")
            if decoded.lstrip().startswith("<"): raise ValueError("HTML instead of CSV")
            sample=decoded[:2500]
        report[fmt]={"status":"parsed","url":url,"final_url":final,"mime":mime,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"sample":sample}
    except Exception as e: report[fmt]={"status":"failed","error":str(e)}
(out/"siat_api_probe.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False))
if not any(r["status"]=="parsed" for r in report.values()): raise SystemExit(1)
