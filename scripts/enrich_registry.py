#!/usr/bin/env python3
"""Phase 5 (v1.3.1): methodological registry fields for all indicators.
Unknown numerator/denominator stay null with definition_status=provisional;
nothing is invented. Idempotent."""
import json, pathlib, re
root=pathlib.Path(__file__).resolve().parent.parent
p=root/"data/indicator_registry.json"; d=json.loads(p.read_text())
MONEY=("uzs","so'm","som","usd","sum")
for i in d["indicators"]:
    urls=i.get("source_urls") or []
    m=re.search(r"siat\.stat\.uz/data/(\d+)", " ".join(urls))
    unit=(i.get("unit") or "").lower()
    support=i.get("spatial_support","")
    if support=="district_measured" and ("%" in unit or "percent" in unit):
        agg="official_aggregate_or_correct_denominator_weighted; never simple mean of percentages"
    elif "per 10,000" in unit or "per 10000" in unit or "per capita" in unit or "per 1,000" in unit:
        agg="reconstruct_from_numerator_and_denominator_or_official_aggregate"
    elif support in ("regional_context","national_context"):
        agg="not_aggregatable_to_district; context only"
    elif support=="district_aggregated_grid":
        agg="documented_grid_aggregation; Namangan combined group never split"
    else:
        agg="sum_if_additive_else_official_aggregate; see calculation"
    i.setdefault("official_code", f"SIAT-{m.group(1)}" if m else None)
    i.setdefault("numerator", None); i.setdefault("denominator", None)
    i.setdefault("unit_multiplier", 1000 if "thousand" in unit else 1)
    i.setdefault("frequency","annual"); i.setdefault("reference_period","calendar year unless source states otherwise")
    i.setdefault("observation_type", i.get("quality_flag") or "observed")
    i.setdefault("aggregation_method", agg)
    i.setdefault("aggregation_weight", "employed" if i["indicator_id"]=="wage" else
                 "labour_force" if i["indicator_id"]=="unemployment" else
                 "population" if "per capita" in unit else None)
    i.setdefault("price_basis","nominal_current_prices" if any(x in unit for x in MONEY) else "not_applicable")
    i.setdefault("seasonal_adjustment","none_annual")
    i.setdefault("source_institution", i.get("source"))
    i.setdefault("source_url", urls[0] if urls else None)
    i.setdefault("source_release_date", None); i.setdefault("retrieval_date", d.get("generated"))
    cov=i.get("coverage") or {}
    i.setdefault("historical_coverage", cov.get("years")); i.setdefault("geographical_coverage", cov.get("districts_with_data"))
    i.setdefault("revision_status","revisions documented in docs/DATA_CORRECTIONS.md")
    i.setdefault("comparability_notes","Administrative breaks flagged in data/geography/; missing remains missing")
    i.setdefault("missing_value_rules","null; never zero-filled or carried forward in historical series")
    i.setdefault("quality_status", i.get("quality_flag"))
    i.setdefault("update_method", i.get("update_path"))
    i.setdefault("definition_status","provisional" if i.get("numerator") is None else "documented")
d["registry_version"]="1.3.1"
p.write_text(json.dumps(d,ensure_ascii=False,indent=1)+"\n")
print(len(d["indicators"]),"indicators enriched")
