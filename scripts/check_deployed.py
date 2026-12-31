"""Fail the deploy if any file the data catalogue promises is absent from the staged site."""
import sys
from pathlib import Path

sys.argv, site = sys.argv[:1], Path(sys.argv[1])
source = (Path(__file__).resolve().parent / "build_data_centre.py").read_text("utf-8")
block = source[source.index("DEPLOYED = {"):]
names = eval(block[len("DEPLOYED = "):block.index("}") + 1])
missing = sorted(n for n in names if not (site / "data" / n).exists())
if missing:
    sys.exit("MISSING from staged site: " + ", ".join(missing))
print(f"all {len(names)} catalogue files staged")

if "const HEAD={};" in (Path(sys.argv[1]) / "index.html").read_text(encoding="utf-8"):
    raise SystemExit("headline figures were not written into index.html (run build_headline.py)")
