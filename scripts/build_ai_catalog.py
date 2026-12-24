"""Build data/ai_catalog.json: the small indicator catalogue used by chat.js.

Holds the 54 SIAT panel indicators (labels in five languages, unit, direction)
from the registry, and the boundary-break years already used by history.html.
"""
import csv
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
registry = json.loads((root / "data/indicator_registry.json").read_text(encoding="utf-8"))
by_id = {i["indicator_id"]: i for i in registry["indicators"]}
with open(root / "data/SIAT_dictionary.csv", encoding="utf-8-sig", newline="") as f:
    panel = list(csv.DictReader(f))
breaks = re.search(r"const BREAKS=(\{.*?\});", (root / "history.html").read_text(encoding="utf-8"))
out = {
    "source": "SIAT — National Statistics Committee of Uzbekistan (siat.stat.uz)",
    "indicators": [
        {"id": r["indicator_id"], "labels": by_id[r["indicator_id"]]["labels"], "unit": r["unit"]}
        for r in panel
    ],
    "boundary_breaks": json.loads(breaks.group(1)),
}
(root / "data/ai_catalog.json").write_text(
    json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(len(out["indicators"]), "indicators;", len(out["boundary_breaks"]), "districts with breaks")
