#!/usr/bin/env python3
"""Phase 11.1: Ochiq Mahalla integration — district -> mahalla index.

Inputs (from Sobirbe/ochiq-mahalla, not vendored here):
  research/stage12/research_display_wide.csv.gz  mahalla_id, name_lat, dist_code,
                                                 sentinel_vegetation_fraction
  research/air_quality/mahalla_pm25.csv          ACAG V6.GL.03 pm25_2024

Outputs:
  data/mahalla_index.json  full index (lazy-fetched by index.html; ~212 KB,
                           too heavy to embed in the profile page)
  data/mahalla_index.csv   one row per mahalla with profile URL
  index.html               embedded MAHALLA summary only (count + modelled
                           PM2.5/vegetation ranges per district group), so the
                           block is useful before the JSON deploys as a file
  data/indicator_registry.json  mahalla_count entry (idempotent)
  data/thematic_maps.json + map.html  mahalla_count added to excluded list
                           (navigation count, not a choropleth indicator)

Deep links verified live 2026-12-23: https://ochiq-mahalla.fly.dev/mahalla/<id>
returns 200 for ids in the site sitemap (9,471 ids, exactly this dataset);
?lang=uz|uzc|kaa|ru|en. The mahalla index page (/mahalla) and district pages
(/tuman/<code>) were retired to redirects, so only profile deep links and the
site root are linked. Namangan city + Namangan district share one mahalla
group (1714401+1714212, 168 mahallas), published combined, never split.
Boundaries predate the 2025 mergers and are not official cadastral boundaries
(Ochiq Mahalla README); names are as sourced (Uzbek Latin).
"""
import csv, gzip, json, re, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://ochiq-mahalla.fly.dev"
COMBINED = "1714401+1714212"


def main(wide_path, pm25_path):
    wide = list(csv.DictReader(gzip.open(wide_path, "rt")))
    pm = {r["mahalla_id"]: float(r["pm25_2024"])
          for r in csv.DictReader(open(pm25_path))}
    assert len(wide) == 9471, len(wide)
    assert {r["mahalla_id"] for r in wide} == set(pm), "mahalla id sets differ"
    groups = defaultdict(list)
    for r in wide:
        groups[r["dist_code"]].append(r)
    assert len(groups) == 205 and COMBINED in groups

    out_groups, summary, rows = {}, {}, []
    for code in sorted(groups):
        ms = sorted(groups[code], key=lambda r: r["name_lat"].lower())
        pm_vals = [pm[r["mahalla_id"]] for r in ms]
        veg = [(r["mahalla_id"], float(r["sentinel_vegetation_fraction"]) * 100)
               for r in ms
               if r["sentinel_vegetation_fraction__status"] == "eligible"
               and r["sentinel_vegetation_fraction"] not in ("", "nan")]
        veg_vals = [v for _, v in veg]
        veg_by_id = dict(veg)
        out_groups[code] = {
            "count": len(ms),
            "pm25_2024_min": round(min(pm_vals), 2),
            "pm25_2024_max": round(max(pm_vals), 2),
            "vegetation_2025_min_pct": round(min(veg_vals), 1) if veg_vals else None,
            "vegetation_2025_max_pct": round(max(veg_vals), 1) if veg_vals else None,
            "vegetation_eligible": len(veg_vals),
            "mahallas": [[int(r["mahalla_id"]), r["name_lat"]] for r in ms],
        }
        summary[code] = [len(ms), round(min(pm_vals), 2), round(max(pm_vals), 2),
                         round(min(veg_vals), 1) if veg_vals else None,
                         round(max(veg_vals), 1) if veg_vals else None]
        for r in ms:
            rows.append({
                "mahalla_id": r["mahalla_id"],
                "mahalla_name": r["name_lat"],
                "district_code": code,
                "pm25_2024_ugm3_modelled": pm[r["mahalla_id"]],
                "vegetation_fraction_2025_pct_modelled":
                    round(veg_by_id[r["mahalla_id"]], 2)
                    if r["mahalla_id"] in veg_by_id else "",
                "profile_url": f"{SITE}/mahalla/{r['mahalla_id']}",
            })
    assert sum(g["count"] for g in out_groups.values()) == 9471
    assert len({r["mahalla_id"] for r in rows}) == 9471

    index = {
        "phase": "11.1",
        "site": SITE,
        "link_pattern": SITE + "/mahalla/{mahalla_id}?lang={uz|uzc|kaa|ru|en}",
        "link_verified": "2026-12-23: sitemap lists 9,471 profile URLs, exactly "
                         "this dataset's ids; sample profile returned 200 with "
                         "?lang=en; /mahalla index and /tuman/<code> redirect "
                         "to the home page (retired), so they are not linked",
        "source": "Sobirbe/ochiq-mahalla research/stage12/research_display_wide.csv.gz "
                  "(names, district assignment, Sentinel-2 vegetation summer 2025) "
                  "and research/air_quality/mahalla_pm25.csv (ACAG V6.GL.03 PM2.5 "
                  "2024); CC BY 4.0. Boundaries predate the 2025 mergers and are "
                  "not official cadastral boundaries. PM2.5 and vegetation are "
                  "modelled estimates, not measurements.",
        "total_mahallas": 9471,
        "district_groups": len(out_groups),
        "combined_group": COMBINED,
        "groups": out_groups,
    }
    (ROOT / "data/mahalla_index.json").write_text(
        json.dumps(index, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")
    with open(ROOT / "data/mahalla_index.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # Embedded summary in index.html (full list stays lazy-fetched).
    embedded = {"site": SITE, "total": 9471, "combined": COMBINED,
                "districts": summary}
    blob = ("/*MAHALLA_START*/const MAHALLA="
            + json.dumps(embedded, ensure_ascii=False, separators=(",", ":"))
            + ";/*MAHALLA_END*/")
    html_path = ROOT / "index.html"
    html = html_path.read_text(encoding="utf-8")
    if "/*MAHALLA_START*/" in html:
        html = re.sub(r"/\*MAHALLA_START\*/.*?/\*MAHALLA_END\*/", blob, html,
                      flags=re.S)
    else:
        marker = "/*COMP_START*/"
        assert marker in html
        html = html.replace(marker, blob + "\n" + marker, 1)
    html_path.write_text(html, encoding="utf-8")

    # Registry entry (idempotent).
    reg_path = ROOT / "data/indicator_registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    if "mahalla_count" not in {i["indicator_id"] for i in reg["indicators"]}:
        reg["indicators"].append({
            "indicator_id": "mahalla_count",
            "theme": "mahalla",
            "tier": "context",
            "spatial_support": "district_measured",
            "unit": "mahallas in Ochiq Mahalla boundary dataset",
            "polarity": "neutral",
            "quality_flag": "derived",
            "source": "Sobirbe/ochiq-mahalla boundary dataset (9,471 mahallas, "
                      "205 district groups; Namangan city + district combined "
                      "168, never split). Boundaries predate the 2025 mergers "
                      "and are not official cadastral boundaries; count is a "
                      "navigation aid to mahalla profiles, not an official "
                      "register count. See docs/MAHALLA_INTEGRATION.md",
            "source_urls": [SITE, "https://github.com/Sobirbe/ochiq-mahalla"],
            "calculation": "Count of mahallas assigned to the district group "
                           "in research_display_wide.csv.gz (dist_code)",
            "licence": "CC BY 4.0 (Ochiq Mahalla data licence)",
            "coverage": {"districts_with_data": 205, "districts_total": 206,
                         "observations": 205, "years": [2025, 2025]},
            "update_frequency": "with Ochiq Mahalla boundary release",
            "update_path": "scripts/build_mahalla_index.py (Phase 11.1)",
            "labels": {
                "uz-Latn": "Mahallalar soni (Ochiq Mahalla)",
                "uz-Cyrl": "Маҳаллалар сони (Ochiq Mahalla)",
                "kaa": "Máhálleler sanı (Ochiq Mahalla)",
                "ru": "Число махаллей (Ochiq Mahalla)",
                "en": "Mahallas in district (Ochiq Mahalla)",
            },
            "definition": None,
            "definition_status": "pending — formal five-language definitions "
                                 "in Phase 13.1; Karakalpak labels pending "
                                 "native review",
        })
        # Phase 14.0 QA: never wipe Phase 13.1 definitions on regeneration.
        _old_path = reg_path
        if _old_path.exists():
            _old = {i["indicator_id"]: i for i in
                    json.loads(_old_path.read_text(encoding="utf-8"))["indicators"]}
            for _ind in reg["indicators"]:
                _prev = _old.get(_ind["indicator_id"])
                if _prev and _prev.get("definition") and not _ind.get("definition"):
                    _ind["definition"] = _prev["definition"]
                    _ind["definition_status"] = _prev["definition_status"]
        reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=1),
                            encoding="utf-8")

    # Thematic catalogue partition: navigation count is excluded, documented.
    them_path = ROOT / "data/thematic_maps.json"
    them = json.loads(them_path.read_text(encoding="utf-8"))
    if "mahalla_count" not in them["excluded_registry_ids"]:
        them["excluded_registry_ids"] = sorted(
            them["excluded_registry_ids"] + ["mahalla_count"])
        them_path.write_text(
            json.dumps(them, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8")
        map_path = ROOT / "map.html"
        map_html = map_path.read_text(encoding="utf-8")
        new_map, n = re.subn(
            r"(/\*THEMATIC_START\*/const THEMATIC=).*?(;/\*THEMATIC_END\*/)",
            lambda m: m.group(1) + json.dumps(
                them, ensure_ascii=False, separators=(",", ":")) + m.group(2),
            map_html, flags=re.S)
        assert n == 1
        map_path.write_text(new_map, encoding="utf-8")

    print(f"{len(out_groups)} district groups, {len(rows)} mahallas, "
          f"index {(ROOT / 'data/mahalla_index.json').stat().st_size} B, "
          f"embedded summary {len(blob.encode())} B")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
