import json,re
from pathlib import Path
out={}
for p in sorted(Path("build/siat_raw").glob("*.json")):
    if not p.stem.isdigit(): continue
    obj=json.loads(p.read_text(encoding="utf-8"))[0]
    fields=[]
    for m in obj["metadata"]:
        label=m.get("name_en","")
        if re.search(r"unit|measure|indicator|method|definition|period|classif|dataset|name of",label,re.I):
            fields.append({k:m.get(k,"") for k in ("name_en","value_en","name_uz","value_uz")})
    out[p.stem]={"metadata_labels":[m.get("name_en","") for m in obj["metadata"]],"fields":fields}
Path("build/siat_metadata_review.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
print(json.dumps(out,ensure_ascii=False))
assert len(out)==18
