# District boundaries — audit and replacement (2026-12-23)

## What was wrong

The previous geometry was the union of pdlpad/SOATO **mahalla contours**
by district. Mahalla contours cover inhabited land only, so the union
had **10,498 holes**, 59 multipart districts, and large unassigned
desert/mountain territory: region unions were far below official area
(Bukhara 25,142 vs ~40,220 km²; Jizzakh 15,359 vs ~21,200;
Surkhandarya 13,955 vs ~20,100; Tashkent region 7,457 vs ~15,258).
Nukus city appeared as three scattered parts (139 + 78 + 73 km²)
because city-assigned mahallas are scattered. Area/density headlines
derived from it were wrong for many districts. Sobir spotted both
symptoms on 2026-12-23.

## Sources compared

| Source | Units | Licence | Verdict |
|---|---|---|---|
| pdlpad/SOATO mahalla union (previous) | 205 groups | CC BY 4.0 | Inhabited land only; holes/gaps above |
| HDX COD-AB (OCHA), valid 2026-01-06 | 199 | CC BY-IGO | Gap-free tiling (448,925 km²), but 7 current units missing (Bo'zatov, Taxiatosh, Ko'kdala, G'ozg'on, Shirin, Tuproqqal'a, Yangihayot) and city polygons are urban cores (Nukus city 17.7 km² vs official 222 km²; Kogon city/district swapped scale) |
| geoBoundaries gbOpen ADM2 (OCHA ROCCA, 2020) | 193 | CC BY 3.0 IGO | Same family, older, fewer units |
| OpenStreetMap admin_level=6 (Geofabrik extract 2026-12-22) | 207 relations | ODbL 1.0 | Current districts incl. the 7 above; Nukus city 216 km² in 3 parts (main + Karatau exclave — genuine, official area 222 km²); overlaps 133 km², 20 holes, some cities missing (Jizzakh, Termiz, Shirin, Urgench, Khiva), Namangan city split into Davlatobod + Yangi Namangan, Yangi Toshkent extra, 3 foreign enclave relations in the extract |
| GADM | — | Non-commercial only | Not used |

## Replacement construction

`data/boundary_source.geojson` (committed, simplified ~20 m,
coordinates 5 dp) is a **planar partition**: OSM district polygons
(simplified 0.0003°) plus HDX polygons inserted for the five units OSM
lacks (Jizzakh city, Termiz city, Farg'ona district, Urgench city,
Khiva city) and the pdlpad mahalla union for Shirin city; all polygon
boundaries polygonised into faces; each face assigned to the smallest
containing district, gap faces to the HDX district containing them.
Namangan city + district stay one combined group (Davlatobod + Yangi
Namangan + Namangan district), matching the statistical grouping used
elsewhere. Yangi Toshkent is merged into Yuqorichirchiq (its parent in
the 206-unit statistical universe); the Uzun enclave into Uzun;
foreign relations excluded.

Result: 205 groups / 206 SOATO codes, union 447,573 km², no overlaps
by construction, region totals plausible against official areas
(Bukhara 39,778; Jizzakh 20,938; Surkhandarya 20,031; Navoi 111,062;
Tashkent region 15,099; Karakalpakstan 166,064 km²). Multipart
districts remain where exclaves are real (Nukus city/Karatau, Uzun
enclave, Samarkand city, Romitan, Konimex) plus small partition
fragments. Area (`district_area.json`) and density are recomputed
from this geometry in CI; `scripts/build_boundaries.py` validates
group/code counts, validity and tiling on every deploy.

Licences: boundary GeoJSON is a derivative database under **ODbL**
(OpenStreetMap contributors) incorporating HDX COD-AB material
(CC BY-IGO, OCHA) and pdlpad/SOATO (CC BY 4.0). Attribution in README
and the data centre. Still **candidate research boundaries, not
official administrative boundaries**.

## Aral Sea and rivers (basemap context)

Aral water/exposed-bed outlines (Natural Earth, public domain) are
drawn **above** district fills, below borders/highlight, full
cross-border extent (no clipping to Uzbekistan — Sobir's correction),
so the bed/water read at national scale like the Uzbek eco-atlas.
Amu Darya and Syr Darya centre-lines (Natural Earth 10m rivers,
public domain) are drawn the same way, soft blue, cross-border,
small italic labels, no legend.

## Display simplification (performance, 2026-12-23)

The deployed `data/district_maps.geojson` is coverage-simplified in CI
(`scripts/build_boundaries.py`, tolerance 0.002°, ~200 m) from the
committed full source `data/boundary_source.geojson`.
Coverage simplification preserves shared borders, so districts still
tile without slivers/gaps; coordinates are rounded to 5 dp and repeated
source/status properties are stripped. Area/density are computed from
the full source (`scripts/build_area.py`), not the display geometry,
so headline area/density are unchanged. The full-precision source
remains in the repository for download/reuse (ODbL attribution above).
