import urllib.request,json
from html.parser import HTMLParser
from urllib.parse import urljoin,urlparse
from pathlib import Path
class Links(HTMLParser):
    def __init__(self): super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if key in ("href","data-url","data-href") and value:
                u=urljoin("https://siat.stat.uz/data/246/",value)
                if urlparse(u).hostname in ("siat.stat.uz","api.siat.stat.uz") and any(x in u.lower() for x in ("csv","json","xlsx","xml","download")):
                    self.links.append(u)
p=Links()
with urllib.request.urlopen(urllib.request.Request("https://siat.stat.uz/data/246/",headers={"User-Agent":"Mozilla/5.0"}),timeout=60) as r: p.feed(r.read().decode("utf-8"))
out=Path("build");out.mkdir(exist_ok=True)
report={"series":246,"links":sorted(set(p.links)),"status":"discovered" if p.links else "unresolved"}
(out/"siat_export_links.json").write_text(json.dumps(report,indent=2))
print(report)
