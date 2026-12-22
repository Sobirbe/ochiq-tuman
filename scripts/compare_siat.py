import argparse, csv, json
from pathlib import Path
from decimal import Decimal, InvalidOperation

KEY = ("soato_code", "year", "indicator_id")
def load(path):
    result = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            k = tuple(r[x] for x in KEY)
            if k in result:
                raise ValueError(f"Duplicate observation: {k}")
            if not k[0].isdigit() or not k[1].isdigit() or not k[2]:
                raise ValueError(f"Invalid observation key: {k}")
            urls = r["source_url"].split()
            if r["source_type"] not in ("SIAT", "SIAT derived") or not urls or not all(
                u.startswith("https://siat.stat.uz/data/") for u in urls
            ):
                raise ValueError(f"Unverified source: {k}")
            try:
                v = Decimal(r["value"]) if r["value"].strip() else None
            except InvalidOperation:
                raise ValueError(f"Invalid value: {k}")
            if v is not None and not v.is_finite():
                raise ValueError(f"Non-finite value: {k}")
            result[k] = (v, r)
    return result

def compare(old, new):
    codes = {k[0] for k in old}
    units = {}
    for k, (_, r) in old.items():
        units.setdefault(k[2], set()).add(r["unit"])
    report = {x: [] for x in ("new", "revised", "missing", "quarantined")}
    for k, (v, r) in new.items():
        if k[0] not in codes or k[2] not in units or r["unit"] not in units[k[2]]:
            report["quarantined"].append({"key": k, "reason": "unknown code, indicator or unit"})
        elif v is None:
            report["missing"].append({"key": k, "reason": "blank candidate"})
        elif k not in old or old[k][0] is None:
            report["new"].append(r)
        elif old[k][0] != v:
            report["revised"].append({"previous": old[k][1], "candidate": r})
    for k in old.keys() - new.keys():
        report["missing"].append({"key": k, "reason": "not supplied; retain baseline"})
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("candidate")
    p.add_argument("--baseline", default="data/SIAT_long.csv")
    p.add_argument("--output", default="build/siat_changes.json")
    args = p.parse_args()
    report = compare(load(args.baseline), load(args.candidate))
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print({k: len(v) for k,v in report.items()})
    if report["quarantined"]:
        raise SystemExit(1)
