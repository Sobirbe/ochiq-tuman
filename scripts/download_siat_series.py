import csv,re,json,hashlib,urllib.request,urllib.error,time,concurrent.futures
from pathlib import Path
from urllib.parse import urlparse
out=Path("build/siat_raw");out.mkdir(parents=True,exist_ok=True)
ids={"238","239"}
for file in ("SIAT_dictionary.csv","SIAT_long.csv"):
    with open(Path("data")/file,encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f):
            for key in ("series URLs","source_url"):
                ids.update(re.findall(r"https://siat\.stat\.uz/data/(\d+)/",r.get(key,"")))
def fetch_once(url):
    u=urlparse(url)
    if u.scheme!="https" or u.hostname!="api.siat.stat.uz": raise ValueError("Unexpected export host")
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Ochiq Tuman research/1.0"}),timeout=60) as r:
        final=urlparse(r.geturl())
        if final.scheme!="https" or final.hostname!="api.siat.stat.uz": raise ValueError("Unexpected redirect")
        raw=r.read(32*1024*1024+1)
    if len(raw)>32*1024*1024: raise ValueError("Oversized response")
    return raw
def fetch(url):
    for attempt in range(4):
        time.sleep(2)
        try: return fetch_once(url)
        except urllib.error.HTTPError as e:
            if e.code not in (429,502,503,504) or attempt==3: raise
            retry=e.headers.get("Retry-After","")
            delay=max(15*2**attempt,int(retry) if retry.isdigit() else 0)
            if delay>120: raise
            time.sleep(delay)
def download(i):
    try:
        endpoint=f"https://api.siat.stat.uz/sdmx/{i}/table/download/?download_format=json"
        meta=json.loads(fetch(endpoint))
        raw=fetch(meta["file"])
        obj=json.loads(raw)
        if not isinstance(obj,(list,dict)) or not obj: raise ValueError("Empty or unexpected JSON")
        (out/f"{i}.json").write_bytes(raw)
        return {"id":i,"status":"downloaded","sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"updated_at":meta.get("updated_at"),"url":meta["file"],"shape":type(obj).__name__,"sample":str(obj)[:600]}
    except Exception as e: return {"id":i,"status":"failed","error":str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool: results=list(pool.map(download,sorted(ids,key=int)))
(out/"manifest.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
print(json.dumps(results,ensure_ascii=False))
if not results or any(r["status"]!="downloaded" for r in results): raise SystemExit(1)
