import json
import os
from config import LIFECYCLE_STAGES

RELATIONSHIPS = [
    {
        "rule_1"      : "sample1.a",
        "rule_2"      : "sample2.iii",
        "type"        : "individual_vs_aggregate",
        "attribute"   : "credit_score",
        "note"        : "individual min 680 but portfolio avg must be 720 — effectively raises bar"
    },
    {
        "rule_1"      : "sample1.c",
        "rule_2"      : "sample2.iii",
        "type"        : "portfolio_cap_tightens_eligibility",
        "attribute"   : "credit_score",
        "note"        : "15% portfolio cap on borderline 680-700 scores makes individual threshold stricter in practice"
    },
    {
        "rule_1"      : "sample1.d",
        "rule_2"      : "sample2.v",
        "type"        : "individual_vs_aggregate",
        "attribute"   : "debt_to_income_ratio",
        "note"        : "individual max 40% but portfolio avg must be 35% — stricter in aggregate"
    },
    {
        "rule_1"      : "sample1.b",
        "rule_2"      : "sample2.ii",
        "type"        : "individual_vs_portfolio_concentration",
        "attribute"   : "coverage_amount",
        "note"        : "individual max $2M but only 10% of portfolio can exceed $1.5M"
    },
    {
        "rule_1"      : "sample1.b",
        "rule_2"      : "sample3.b",
        "type"        : "coverage_determines_fee",
        "attribute"   : "coverage_amount",
        "note"        : "coverage amount set in eligibility directly determines annual service fee"
    }
]

def build_lifecycle(all_rules):
    lifecycle = {}

    for stage, info in LIFECYCLE_STAGES.items():
        stage_rules = [
            r for r in all_rules
            if r.get("rule_id") in info["sections"]
        ]
        lifecycle[stage] = {
            "description": info["description"],
            "rule_ids"   : [r["rule_id"] for r in stage_rules],
            "rule_count" : len(stage_rules)
        }
        if "triggers" in info:
            lifecycle[stage]["triggers"] = info["triggers"]
    return lifecycle

if __name__ == "__main__":
    all_rules = []
    for name in ["sample1", "sample2", "sample3"]:
        path = f"output/{name}.json"
        if os.path.exists(path):
            with open(path) as f:
                all_rules.extend(json.load(f))

    lifecycle = build_lifecycle(all_rules)

    output = {
        "relationships": RELATIONSHIPS,
        "lifecycle"    : lifecycle
    }

    with open("output/relationships.json", "w") as f:
        json.dump(output, f, indent=2)

    print(f"Saved {len(RELATIONSHIPS)} relationships")
    print(f"Saved {len(lifecycle)} lifecycle stages")