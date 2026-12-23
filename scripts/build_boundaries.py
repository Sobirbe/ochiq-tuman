"""Build district boundary geometries from the committed source partition.

Source (docs/BOUNDARIES.md): OpenStreetMap admin_level=6 relations
(ODbL, Geofabrik Uzbekistan extract 2026-12-22) planar-partitioned so
districts tile without gaps/overlaps; HDX COD-AB (CC BY-IGO) polygons
inserted for units OSM lacks and used to assign gap faces; pdlpad/SOATO
mahalla union (CC BY 4.0) for Shirin city. 205 groups / 206 SOATO codes
(Namangan city + district combined). Candidate research boundaries,
not official administrative boundaries.
"""
import json
from pathlib import Path
from shapely import coverage_simplify
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

DISPLAY_TOLERANCE = 0.002  # degrees (~200 m); coverage simplification
# preserves shared borders, so districts still tile without slivers.
# Full-precision source stays in data/boundary_source.geojson (repo);
# area/density are computed from that source, not this display geometry.

def main():
    src = json.loads(Path("data/boundary_source.geojson").read_text())
    features = src["features"]
    codes = [c for f in features for c in f["properties"]["soato_candidates"]]
    assert len(features) == 205, len(features)
    assert len(codes) == 206 and len(set(codes)) == 206
    geoms = []
    for f in features:
        g = shape(f["geometry"])
        assert g.is_valid and not g.is_empty and g.geom_type in ("Polygon", "MultiPolygon"), f["properties"]["map_group"]
        geoms.append(g)
    union = unary_union(geoms)
    total = sum(g.area for g in geoms)
    # Partition must tile: overlaps/gaps inside the union are negligible.
    assert abs(total - union.area) / union.area < 0.001, (total, union.area)
    simplified = coverage_simplify(geoms, tolerance=DISPLAY_TOLERANCE)
    def rounded(obj):
        if isinstance(obj, float):
            return round(obj, 5)
        if isinstance(obj, (list, tuple)):
            return [rounded(v) for v in obj]
        return obj
    display = []
    for f, g in zip(features, simplified):
        assert g.is_valid and not g.is_empty, f["properties"]["map_group"]
        m = mapping(g)
        display.append({
            "type": "Feature",
            "properties": {k: f["properties"][k]
                           for k in ("map_group", "soato_candidates")},
            "geometry": {"type": m["type"],
                         "coordinates": rounded(m["coordinates"])},
        })
    out = Path("build"); out.mkdir(exist_ok=True)
    (out / "district_candidates.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": display},
                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(features)} boundary groups; {len(codes)} SOATO codes; tiling overlap ratio {abs(total-union.area)/union.area:.2e}")

if __name__ == "__main__":
    main()
