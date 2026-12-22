import csv, json, re, hashlib, urllib.request, datetime, concurrent.futures
from pathlib import Path
urls=set()
for file in ("SIAT_dictionary.csv","SIAT_long.csv"):
    with open(Path("data")/file,encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            for key in ("series URLs","source_url"):
                urls.update(re.findall(r"https://siat\.stat\.uz/data/\d+/",row.get(key,"")))
def check(url):
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"Ochiq-Tuman research source monitor/1.0"})
        with urllib.request.urlopen(req,timeout=35) as r:
            body=r.read(16*1024*1024+1)
            if len(body)>16*1024*1024: raise ValueError("response exceeds size limit")
            return {"url":url,"status":"reachable","http":r.status,"sha256":hashlib.sha256(body).hexdigest(),"bytes":len(body),"content_type":r.headers.get("Content-Type"),"final_url":r.geturl()}
    except Exception as e:
        return {"url":url,"status":"source_unavailable","error":str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(check,sorted(urls)))
out={"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"mode":"source availability only; not statistical release detection","sources":results}
Path("build").mkdir(exist_ok=True)
Path("build/siat_monitor.json").write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
if not results or any(r["status"]!="reachable" for r in results): raise SystemExit(1)
