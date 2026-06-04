import json
import os

COMPUTED_METRICS = {
    "sample1.c": {
        "name"       : "is_borderline_portfolio_under_15_percent",
        "formula"    : "count(policies where credit_score between 680 and 700) / total_policies * 100 <= 15",
        "depends_on" : ["credit_score", "total_portfolio_count"],
        "type"       : "boolean",
        "stage"      : "portfolio_check"
    },
    "sample1.d": {
        "name"       : "effective_dti_limit",
        "formula"    : "45 if co_signer_credit_score > 750 else 40",
        "depends_on" : ["debt_to_income_ratio", "co_signer_credit_score"],
        "type"       : "numeric",
        "stage"      : "eligibility_check"
    },
    "sample1.g": {
        "name"       : "effective_income_minimum",
        "formula"    : "25000 if enrolled_in_assistance_program else 35000",
        "depends_on" : ["annual_income", "assistance_program_enrollment"],
        "type"       : "numeric",
        "stage"      : "eligibility_check"
    },
    "sample2.i": {
        "name"       : "is_single_state_under_25_percent",
        "formula"    : "max(count(policies by state) / total_policies * 100) <= 25",
        "depends_on" : ["policy_origin_state", "total_portfolio_count"],
        "type"       : "boolean",
        "stage"      : "portfolio_check"
    },
    "sample2.iii": {
        "name"       : "is_avg_credit_score_above_720",
        "formula"    : "weighted_avg(credit_score across all policies) >= 720",
        "depends_on" : ["credit_score", "policy_weight"],
        "type"       : "boolean",
        "stage"      : "portfolio_check"
    },
    "sample3.c": {
        "name"       : "late_payment_fee_amount",
        "formula"    : "max(min(overdue_amount * 0.02, 500), 25)",
        "depends_on" : ["overdue_amount", "days_overdue"],
        "type"       : "numeric",
        "stage"      : "event_triggered"
    },
    "sample3.d": {
        "name"       : "early_termination_fee_amount",
        "formula"    : "3 * (coverage_amount * 0.0035 / 12)",
        "depends_on" : ["coverage_amount", "months_active"],
        "type"       : "numeric",
        "stage"      : "event_triggered"
    }
}

def add_computed_metrics(rules):
    for rule in rules:
        rule_id = rule.get("rule_id")
        if rule_id in COMPUTED_METRICS:
            rule["computed_metric"] = COMPUTED_METRICS[rule_id]
    return rules

if __name__ == "__main__":
    for name in ["sample1", "sample2", "sample3"]:
        path = f"output/{name}.json"
        if os.path.exists(path):
            with open(path) as f:
                rules = json.load(f)

            rules = add_computed_metrics(rules)

            with open(path, "w") as f:
                json.dump(rules, f, indent=2)

            print(f"Added computed metrics to {name}.json")