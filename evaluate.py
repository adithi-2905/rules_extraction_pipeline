import json
import os

def load_json(path):
    with open(path) as f:
        return json.load(f)

def match_rule(extracted, ground_truth):
    best = (False, False)
    for gt in ground_truth:
        attribute_match = (
            str(extracted.get("attribute","")).lower() ==
            str(gt.get("attribute","")).lower()
        )
        type_match = (
            extracted.get("rule_type") ==
            gt.get("rule_type")
        )
        if attribute_match and type_match:
            limit_match = (extracted.get("limit") == gt.get("limit"))
            if limit_match:
                return True, True
            best = (True, False)
    return best

def compute_metrics(extracted, ground_truth):
    correct_type  = 0
    correct_full  = 0
    per_type      = {}
    rule_types    = ["user_condition","portfolio_limit","fee"]

    for rule in extracted:
        matched, limit_correct = match_rule(rule, ground_truth)
        if matched:
            correct_type += 1
            if limit_correct:
                correct_full += 1

    total_extracted = len(extracted)
    total_actual    = len(ground_truth)

    precision = correct_type / total_extracted if total_extracted else 0
    recall    = correct_type / total_actual    if total_actual    else 0
    f1        = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0 else 0
    )

    for rt in rule_types:
        gt_type  = [r for r in ground_truth if r.get("rule_type") == rt]
        ext_type = [r for r in extracted    if r.get("rule_type") == rt]
        correct  = sum(
            1 for r in ext_type
            if any(
                r.get("attribute","").lower() ==
                g.get("attribute","").lower()
                for g in gt_type
            )
        )
        p = correct / len(ext_type) if ext_type else 0
        r = correct / len(gt_type)  if gt_type  else 0
        f = 2*p*r/(p+r) if (p+r) > 0 else 0
        per_type[rt] = {
            "precision"      : round(p, 3),
            "recall"         : round(r, 3),
            "f1"             : round(f, 3),
            "total_extracted": len(ext_type),
            "total_actual"   : len(gt_type)
        }

    return {
        "overall" : {
            "precision"      : round(precision, 3),
            "recall"         : round(recall,    3),
            "f1"             : round(f1,         3),
            "correct"        : correct_type,
            "correct_full"   : correct_full,
            "total_extracted": total_extracted,
            "total_actual"   : total_actual
        },
        "per_type": per_type
    }

if __name__ == "__main__":
    ground_truth = load_json("output/ground_truth.json")
    extracted    = []

    for name in ["sample1","sample2","sample3"]:
        path = f"output/{name}.json"
        if os.path.exists(path):
            extracted.extend(load_json(path))

    print(f"Extracted: {len(extracted)} rules")
    print(f"Ground truth: {len(ground_truth)} rules")

    metrics = compute_metrics(extracted, ground_truth)

    print("\n=== OVERALL ===")
    print(f"Precision    : {metrics['overall']['precision']}")
    print(f"Recall       : {metrics['overall']['recall']}")
    print(f"F1           : {metrics['overall']['f1']}")
    print(f"Correct full : {metrics['overall']['correct_full']} / {metrics['overall']['total_extracted']}")

    print("\n=== PER TYPE ===")
    for rt, m in metrics["per_type"].items():
        print(f"{rt:20} P:{m['precision']} R:{m['recall']} F1:{m['f1']}")

    with open("output/metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    print("\nSaved to output/metrics.json")