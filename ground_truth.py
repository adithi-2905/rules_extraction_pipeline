import os
import json
from openai import OpenAI
from dotenv import load_dotenv
from config import SAMPLES

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

PROMPT = """
You are a policy rule expert.

Read this policy section and extract EVERY rule.

Section: {text}

For each rule return:
{{
    "rule_id"  : "section.label",
    "rule_type": "user_condition/portfolio_limit/fee",
    "attribute": "what is measured",
    "operator" : ">= or <= or > or < or == or null",
    "limit"    : numeric or null,
    "unit"     : "% or $ or days or months or null",
    "bounds"   : {{"minimum": numeric or null, "maximum": numeric or null}} or null,
    "depends_on": {{"attribute": "...", "condition": "...", "override_limit": numeric or null}} or null,
    "raw_text" : "original sentence"
}}

Return ONLY valid JSON array. No preamble.
"""

def generate_ground_truth(name, text):
    try:
        response = client.chat.completions.create(
            model    = "gpt-4o-mini",
            messages = [{"role": "user", "content": PROMPT.format(text=text)}]
        )
        content = response.choices[0].message.content.strip()
        content = content.replace("```json","").replace("```","").strip()
        rules   = json.loads(content)
        for rule in rules:
            rule["source"] = name
        return rules
    except Exception as e:
        print(f"Error: {e}")
        return []

if __name__ == "__main__":
    os.makedirs("output", exist_ok=True)
    all_ground_truth = []

    for name, text in SAMPLES.items():
        print(f"Generating ground truth for {name}...")
        rules = generate_ground_truth(name, text)
        all_ground_truth.extend(rules)
        print(f"Found {len(rules)} rules")

    with open("output/ground_truth.json", "w") as f:
        json.dump(all_ground_truth, f, indent=2)

    print(f"\nSaved {len(all_ground_truth)} rules to output/ground_truth.json")