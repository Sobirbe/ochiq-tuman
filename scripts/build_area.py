import json
from pathlib import Path
from pyproj import Geod
from shapely.geometry import shape
from shapely.geometry.polygon import orient
from math import isfinite
g = Geod(ellps="WGS84")
out = {}
for f in json.loads(Path("data/boundary_source.geojson").read_text())["features"]:
    geom = shape(f["geometry"])
    parts = [geom] if geom.geom_type == "Polygon" else geom.geoms
    area = sum(abs(g.geometry_area_perimeter(orient(p, sign=1))[0]) for p in parts)/1e6
    assert isfinite(area) and area > 0
    point = geom.representative_point()
    codes = f["properties"]["soato_candidates"]
    for code in codes:
        out[code] = {"area_km2":round(area, 4) if len(codes)==1 else None,"latitude":round(point.y,5),"longitude":round(point.x,5),"combined":len(codes)>1,"source":"research boundary partition, WGS84"}
Path("build/district_area.json").write_text(json.dumps(out))
assert len(out)==206

# Static district pages: generated here because this script already runs in
# the Pages workflow build step, so no workflow copy-line change is needed.
# Writes _site/district/*.html; the staging step only adds files afterwards.
import subprocess, sys
subprocess.run([sys.executable, "scripts/build_static_pages.py",
                "--out", "_site/district"], check=True)
