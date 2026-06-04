import os
import json
from dotenv import load_dotenv

load_dotenv()

def run():
    print("=" * 50)
    print("RULE EXTRACTION PIPELINE")
    print("=" * 50)

    print("\nStep 1: Extracting rules...")
    from extract import process_document
    from config import SAMPLES

    os.makedirs("output", exist_ok=True)
    all_rules = []

    for name, text in SAMPLES.items():
        print(f"  Processing {name}...")
        rules = process_document(name, text)
        all_rules.extend(rules)
        with open(f"output/{name}.json", "w") as f:
            json.dump(rules, f, indent=2)

    matched = sum(1 for r in all_rules if not r.get("needs_review"))
    unmatched = sum(1 for r in all_rules if r.get("needs_review"))
    print(f"  Extracted {len(all_rules)} rules ({matched} matched, {unmatched} unmatched)")

    print("\nStep 2: Adding computed metrics...")
    from normalize import add_computed_metrics
    for name in ["sample1", "sample2", "sample3"]:
        with open(f"output/{name}.json") as f:
            rules = json.load(f)
        rules = add_computed_metrics(rules)
        with open(f"output/{name}.json", "w") as f:
            json.dump(rules, f, indent=2)
    print("  Done!")

    print("\nStep 3: Building relationships...")
    from relationships import build_lifecycle, RELATIONSHIPS
    lifecycle = build_lifecycle(all_rules)
    with open("output/relationships.json", "w") as f:
        json.dump({
            "relationships": RELATIONSHIPS,
            "lifecycle": lifecycle
        }, f, indent=2)
    print(f"  Saved {len(RELATIONSHIPS)} relationships")

    print("\n" + "=" * 50)
    print("RESULTS")
    print("=" * 50)
    print(f"\nMatched  : {matched}")
    print(f"Unmatched: {unmatched}")
    print("\nCheck output/ folder for results.")
    print("\nDone!")

if __name__ == "__main__":
    run()