"""Build candidate district geometries; never publish without administrative review."""
import io
import json
import urllib.request
import zipfile
from pathlib import Path
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

REV = "57b7cf0b79360e37fc6e34567146b7955b1263f9"
URL = f"https://codeload.github.com/pdlpad/SOATO/zip/{REV}"

def main():
    groups = {}
    with urllib.request.urlopen(URL, timeout=120) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))
    seen = set()
    for path in archive.namelist():
        if "/data/polygons/" not in path or not path.endswith(".geojson"):
            continue
        for feature in json.loads(archive.read(path))["features"]:
            props = feature["properties"]
            code = str(props["district_soato"])
            mid = str(props["mahalla_id"])
            if mid in seen:
                raise ValueError(f"Duplicate mahalla: {mid}")
            seen.add(mid)
            geom = shape(feature["geometry"])
            if geom.is_empty or not geom.is_valid or geom.geom_type not in ("Polygon", "MultiPolygon"):
                raise ValueError(f"Invalid polygon: {mid}")
            groups.setdefault(code, []).append(geom)
    if not groups:
        raise ValueError("No district groups found")
    features = []
    for code, geoms in sorted(groups.items()):
        geom = unary_union(geoms)
        if not geom.is_valid or geom.geom_type not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"Invalid district union: {code}")
        features.append({"type":"Feature","properties":{"map_group":code,"soato_candidates":code.split("+"),"mahalla_count":len(geoms),"status":"candidate_not_official","source_revision":REV},"geometry":mapping(geom)})
    out = Path("build")
    out.mkdir(exist_ok=True)
    (out / "district_candidates.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features}, ensure_ascii=False), encoding="utf-8")
    print(f"{len(features)} candidate groups; {len(seen)} mahallas. Official crosswalk and licence review required.")

if __name__ == "__main__":
    main()
