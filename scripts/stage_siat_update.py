import csv,json,hashlib
from pathlib import Path
from collections import Counter
from decimal import Decimal
baseline=Path("data/SIAT_long.csv")
def read(p):
    with open(p,encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def key(r): return tuple(r[k] for k in ("soato_code","year","indicator_id"))
old={key(r):r for r in read(baseline)}
rows=read("build/siat_recalculated.csv")
seen=set(); changes=[]; counts=Counter()
codes={k[0] for k in old}; indicators={k[2] for k in old}
for r in rows:
    k=key(r)
    if k in seen or k[0] not in codes or k[2] not in indicators: raise ValueError(k)
    seen.add(k)
    if not r["candidate"].strip(): raise ValueError(("blank candidate",k))
    v=Decimal(r["candidate"])
    if not v.is_finite(): raise ValueError(k)
    status=r["status"]
    if status not in ("exact","rounding_compatible","different","new"): raise ValueError(status)
    if (k in old)!=(status!="new"): raise ValueError(("baseline mismatch",k))
    counts[status]+=1
    if status in ("different","new"): changes.append(r)
missing=sorted(old.keys()-seen)
report={"baseline_sha256":hashlib.sha256(baseline.read_bytes()).hexdigest(),"counts":dict(counts),"missing_baseline":missing,"review_required":changes,"publication_authorized":False}
Path("build").mkdir(exist_ok=True)
Path("build/siat_update_review.json").write_text(json.dumps(report,indent=2))
print(json.dumps({"counts":dict(counts),"missing":len(missing),"publication_authorized":False}))
print(json.dumps({"candidate_preview":changes[:20],"preview_truncated":len(changes)>20},ensure_ascii=False))
if missing: raise SystemExit("Baseline coverage loss; review required")
