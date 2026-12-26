#!/usr/bin/env python3
"""Phase 4 (v1.3.0): administrative geography tables from admin_crosswalk.

Generates data/geography/{administrative_history,district_lineage,
boundary_events,historical_crosswalk}.csv and comparable_panel.json.
No historical allocation is invented: constant-geography reconstruction is
only flagged possible where no boundary event affects the district.
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
cross = json.loads((root/"data/admin_crosswalk.json").read_text())
names = json.loads((root/"data/district_names.json").read_text())
districts = names["districts"] if isinstance(names, dict) else names
by_code = {str(d.get("soato_code") or d.get("code")): d for d in districts}
out = root/"data/geography"; out.mkdir(exist_ok=True)

def name(code):
    d = by_code.get(str(code), {})
    return d.get("name_uz_lat") or d.get("uz_lat") or d.get("name_en") or ""

events = cross["events"]
with open(out/"boundary_events.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["event_id","type","date","effect_year","soato_code","district_name_uz_lat","role","confidence","source_act","source_url","note_en"])
    for e in events:
        for d in e["districts"]:
            w.writerow([e["id"],e["type"],e.get("date",""),e.get("effect_year",""),d["soato_code"],name(d["soato_code"]),d["role"],e.get("confidence",""),e.get("source_act",""),e.get("source_url",""),e.get("note_en","")])

breaks = cross.get("breaks_by_soato",{})
with open(out/"administrative_history.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["soato_code","district_name_uz_lat","region_soato","break_years","event_ids","comparability_status"])
    for code in sorted(by_code):
        ev=[e["id"] for e in events if any(d["soato_code"]==code for d in e["districts"])]
        w.writerow([code,name(code),code[:4],";".join(map(str,breaks.get(code,[]))),";".join(ev),
                    "break_affected" if code in breaks else "no_recorded_break_2010_onward"])

with open(out/"district_lineage.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["event_id","soato_code","district_name_uz_lat","role","effect_year","related_soato_codes","comparability_status"])
    for e in events:
        codes=[d["soato_code"] for d in e["districts"]]
        for d in e["districts"]:
            w.writerow([e["id"],d["soato_code"],name(d["soato_code"]),d["role"],e.get("effect_year",""),
                        ";".join(c for c in codes if c!=d["soato_code"]),"break_at_effect_year"])

with open(out/"historical_crosswalk.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["soato_code","district_name_uz_lat","mode_a_historical","mode_b_constant_geography","mode_c_comparable_panel_2010_2026"])
    for code in sorted(by_code):
        affected = code in breaks
        w.writerow([code,name(code),"original_observations",
                    "not_reconstructed_boundary_event" if affected else "same_geography_no_recorded_event",
                    "excluded_break_affected" if affected else "included"])

comparable=[c for c in sorted(by_code) if c not in breaks]
panel={"generated_from":"data/admin_crosswalk.json","universe":len(by_code),
 "break_affected":sorted(breaks),"comparable_2010_2026":comparable,
 "n_comparable":len(comparable),
 "note":"Mode C excludes districts with a recorded series break; Mode B reconstruction is not invented where boundary events occurred. Samarqand tumani abolition finding remains parked per owner instruction and is not applied."}
(out/"comparable_panel.json").write_text(json.dumps(panel,ensure_ascii=False,indent=1)+"\n")
print(f"events={len(events)} districts={len(by_code)} break_affected={len(breaks)} comparable={len(comparable)}")
