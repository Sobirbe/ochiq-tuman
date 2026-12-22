"""Compare candidate map identifiers against the published SIAT panel."""
import csv
import json
from pathlib import Path

def main():
    with open("data/SIAT_panel.csv", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if "soato_code" not in reader.fieldnames:
            raise ValueError(f"Unexpected panel columns: {reader.fieldnames}")
        codes = {r["soato_code"].strip() for r in reader if r["soato_code"].strip()}
    features = json.loads(Path("build/district_candidates.geojson").read_text())["features"]
    crosswalk = {}
    for feature in features:
        props = feature["properties"]
        for code in props["soato_candidates"]:
            if code in crosswalk:
                raise ValueError(f"Duplicate map assignment: {code}")
            crosswalk[code] = props["map_group"]
    report = {"statistical_codes": len(codes), "mapped_codes": len(codes & crosswalk.keys()), "missing": sorted(codes - crosswalk.keys()), "extra": sorted(crosswalk.keys() - codes), "combined_groups": sorted({v for v in crosswalk.values() if "+" in v}), "status": "candidate_only"}
    Path("build/map_crosswalk_qa.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    if report["missing"] or report["extra"]:
        raise SystemExit("Crosswalk requires review")
    Path("build/map_crosswalk.json").write_text(json.dumps(crosswalk, indent=2))

if __name__ == "__main__":
    main()
