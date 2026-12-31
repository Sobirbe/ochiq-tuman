#!/usr/bin/env python3
"""Put the four headline figures of every district into index.html, so the profile
header can be drawn before the full data panel has downloaded.

Runs on the staged copy at deploy time (area is itself generated in CI):
    python scripts/build_headline.py _site/index.html build/district_area.json
"""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
page, area_path = Path(sys.argv[1]), Path(sys.argv[2])
area = json.loads(area_path.read_text(encoding="utf-8"))

latest = {}
with (ROOT / "data/SIAT_panel.csv").open(encoding="utf-8-sig", newline="") as fh:
    for r in csv.DictReader(fh):
        v = r["population"].strip()
        if v and (r["soato_code"] not in latest or int(r["year"]) > latest[r["soato_code"]][0]):
            latest[r["soato_code"]] = (int(r["year"]), float(v))

head = {}
for code, (year, pop) in latest.items():
    same = [p for y, p in latest.values() if y == year]
    a = area.get(code, {})
    head[code] = [pop, year, 1 + sum(p > pop for p in same), len(same),
                  a.get("area_km2"), 1 if a.get("combined") else 0]

block = "/*HEAD_START*/const HEAD=" + json.dumps(head, separators=(",", ":")) + ";/*HEAD_END*/"
html, n = re.subn(r"/\*HEAD_START\*/.*?/\*HEAD_END\*/", lambda _: block,
                  page.read_text(encoding="utf-8"), flags=re.S)
if n != 1:
    raise SystemExit(f"HEAD markers not found exactly once in {page}")
page.write_text(html, encoding="utf-8")
print(f"headline figures for {len(head)} territories written to {page}")
