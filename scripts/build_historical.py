"""Phase 8.0: historical expansion inventory outputs.

Publishes only what passes admission:
- SIAT national-context demographic series from 1991 (sections 4/5 are
  national-only; district SIAT series all start 2010, wage 2017,
  services 2020, hot-water/heating 2016 — verified against source).
- Administrative crosswalk seed: district formations stated in SIAT
  dataset metadata notes + series breaks detected in the panel
  (year-on-year population change >12%), flagged, never spliced.

District-level pre-2010 data is catalogued in docs/HISTORICAL_INVENTORY.md
as a gap with exact next steps (GESIS ZA8463 academic-only licence,
print/paywalled yearbooks). Missing stays missing, never zero.
Run from repository root: python3 scripts/build_historical.py
"""
import csv
import json
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Ochiq Tuman research/1.0"}

# indicator_id -> SIAT dataset id (national context, thousand persons)
NATIONAL = {
    "national_population": 2441,
    "national_births": 2429,
    "national_deaths": 2431,
}
# Formations stated verbatim in SIAT metadata notes (datasets 2429/2431),
# keyed by SOATO code; year = first year in panel.
FORMATIONS = {
    "1735209": (2020, "Bozatov district established 2020 (SIAT metadata note)"),
    "1735228": (2018, "Takhiatash city closed 2013, formed 2018 as Takhiatash district (SIAT metadata note)"),
    "1710405": (2018, "Shahrisabz city established 2018 (SIAT metadata note)"),
    "1712412": (2020, "Gazgan city established 2020 (SIAT metadata note)"),
    "1722203": (2020, "Bandikhan district established 2020 (SIAT metadata note)"),
    "1727401": (2018, "Nurafshan city established 2018 (SIAT metadata note)"),
    "1727415": (2018, "Ahangaron city established 2018 (SIAT metadata note)"),
    "1727424": (2018, "Yangiyul city established 2018 (SIAT metadata note)"),
    "1727265": (2018, "Tashkent district established 2018 (SIAT metadata note)"),
    "1733406": (2018, "Khiva city established 2018 (SIAT metadata note)"),
    "1733221": (2021, "Tuproqqala district established 2021 (SIAT metadata note)"),
    "1726292": (2021, "Yangihayot district established 2021 (SIAT metadata note)"),
    "1710240": (2023, "First panel year 2023; formation year to confirm against official source (Phase 8.1)"),
}
BREAK_THRESHOLD = 0.12


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=90) as r:
        if not r.geturl().startswith("https://api.siat.stat.uz/"):
            raise ValueError(f"unexpected redirect {r.geturl()}")
        return json.loads(r.read())


def main():
    series = {}
    for iid, ds in NATIONAL.items():
        meta = get(f"https://api.siat.stat.uz/sdmx/{ds}/table/download/?download_format=json")
        obj = get(meta["file"])[0]
        rows = obj["data"]
        assert len(rows) == 1 and str(rows[0]["Code"]) == "1700", (iid, rows[:1])
        pts = {int(k): v for k, v in rows[0].items()
               if len(k) == 4 and k.isdigit() and v not in (None, "", "-")}
        assert min(pts) == 1991 and all(v > 0 for v in pts.values()), iid
        series[iid] = {"siat_dataset": ds, "unit": "thousand persons",
                       "spatial_support": "national_context",
                       "source_url": f"https://siat.stat.uz/data/{ds}/",
                       "points": {str(y): pts[y] for y in sorted(pts)}}
    hist = {"generated": "2026-12-22", "phase": "8.0",
            "note": "National context only; never copied into districts. "
                    "Pre-2010 points are sparse (1991/1995/2000/2005) as "
                    "published; no interpolation.",
            "series": series}
    (ROOT / "data/historical_context.json").write_text(
        json.dumps(hist, ensure_ascii=False, indent=1) + "\n")
    with open(ROOT / "data/historical_context.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["indicator_id", "year", "value", "unit",
                    "spatial_support", "source_url"])
        for iid, s in series.items():
            for y, v in s["points"].items():
                w.writerow([iid, y, v, s["unit"], s["spatial_support"],
                            s["source_url"]])

    panel = list(csv.DictReader(open(ROOT / "data/SIAT_panel.csv",
                                      encoding="utf-8-sig")))
    by = defaultdict(list)
    names = {}
    for r in panel:
        by[r["soato_code"]].append(r)
        names[r["soato_code"]] = r["district_name_uz_lat"]
    events = []
    for code, (year, note) in sorted(FORMATIONS.items()):
        rows = sorted(by[code], key=lambda r: int(r["year"]))
        first = min(int(r["year"]) for r in rows if r["population"])
        assert first == year, (code, first, year)
        events.append({"soato_code": code, "district_name_uz_lat": names[code],
                       "event": "formation", "year": year, "note": note,
                       "source": "SIAT dataset metadata (2429/2431) + panel first year"})
    breaks = {}
    for code, rows in sorted(by.items()):
        rows = sorted(rows, key=lambda r: int(r["year"]))
        for a, b in zip(rows, rows[1:]):
            if a["population"] and b["population"]:
                ch = float(b["population"]) / float(a["population"]) - 1
                if abs(ch) > BREAK_THRESHOLD:
                    breaks.setdefault(code, []).append(int(b["year"]))
                    events.append({
                        "soato_code": code,
                        "district_name_uz_lat": names[code],
                        "event": "series_break", "year": int(b["year"]),
                        "note": f"Population {a['population']} ({a['year']}) -> "
                                f"{b['population']} ({b['year']}), {ch*100:+.1f}%: "
                                "boundary/administrative change, not organic "
                                "change; official act to confirm (Phase 8.1)",
                        "source": "Detected in SIAT panel; threshold >12% YoY"})
    cross = {"generated": "2026-12-22", "phase": "8.0 seed for 8.1",
             "status": "Formations sourced from SIAT metadata; breaks "
                       "detected from panel and flagged pending official "
                       "confirmation. Series are flagged, never spliced.",
             "breaks_by_soato": breaks, "events": events}
    (ROOT / "data/admin_crosswalk.json").write_text(
        json.dumps(cross, ensure_ascii=False, indent=1) + "\n")
    print("national:", {k: (min(map(int, v["points"])),
                             max(map(int, v["points"])),
                             len(v["points"])) for k, v in series.items()})
    print("formations:", len(FORMATIONS), "break districts:", len(breaks),
          "break events:", sum(len(v) for v in breaks.values()))


if __name__ == "__main__":
    main()
