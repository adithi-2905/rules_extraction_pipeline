import re
import json
import os
from openai import OpenAI
from dotenv import load_dotenv
from config import SAMPLES

load_dotenv()
api_key=os.getenv("OPENAI_API_KEY")
if not api_key:
    sys.exit("Error: OPENAI_API_KEY not found in environment variables.")

client = OpenAI(api_key=api_key)

EXTRACTION_PROMPT = EXTRACTION_PROMPT = """
You are a policy rule extraction expert. Your task is to extract structured rules from policy document text.

Policy documents contain business rules written in natural language. Extract each rule and return it as a JSON object with the specified schema.

TEXT TO EXTRACT:
{text}

RULE ID: {rule_id}

OUTPUT SCHEMA:
Return a JSON object (NOT an array) with these fields:
{{
  "rule_type": "user_condition" | "portfolio_limit" | "fee",
  "attribute": "name of what is being measured",
  "operator": ">=" | "<=" | ">" | "<" | "==" | null,
  "limit": numeric value or null,
  "unit": "%" | "$" | "days" | "months" | null,
  "bounds": {{"minimum": numeric or null, "maximum": numeric or null}} or null,
  "depends_on": {{"attribute": "what this depends on", "condition": "the condition", "override_limit": numeric or null}} or null
}}

RULE TYPE DEFINITIONS:
- "user_condition": Rule applies to an individual applicant (eligibility checks)
- "portfolio_limit": Rule applies to the overall portfolio or aggregate (portfolio constraints)
- "fee": Rule about charges, penalties, or costs

FIELD RULES:
1. attribute: Extract what is being measured. Examples: "credit_score", "coverage_amount", "debt_to_income_ratio", "payment_overdue_days", "annual_income", "residence", "portfolio_concentration", "weighted_avg_credit_score"

2. operator: The comparison operator used in the rule
   - Use ">=" for "at least", "not less than", "minimum"
   - Use "<=" for "shall not exceed", "no more than", "maximum"
   - Use ">" for "more than", "greater than"
   - Use "<" for "less than", "below"
   - Use "==" for exact matches or equality
   - Use null ONLY for fee rules where no operator applies

3. limit: The threshold value from the rule
   - Extract as a number (e.g., 680, 2000000, 40, 35000)
   - Use null if no numeric threshold exists
   - Include decimals for percentages (e.g., 0.35 for 0.35%)

4. unit: The unit of measurement
   - "%" for percentages
   - "$" for dollar amounts
   - "days" for day counts
   - "months" for month counts
   - null if no unit applies

5. bounds: ONLY include if the rule specifies both a minimum AND maximum
   - Example: "fee of 2% of the overdue amount, subject to a minimum of $25 and a maximum of $500"
   - bounds: {{"minimum": 25, "maximum": 500}}
   - Use null otherwise

6. depends_on: Include ONLY if the rule has a condition or exception
   - Example: "45% if the applicant has a co-signer with a credit score above 750"
   - depends_on: {{"attribute": "co_signer_credit_score", "condition": "above 750", "override_limit": 45}}
   - Use null if no dependency/condition

EXAMPLES:

Rule: "Each applicant must have a credit score of at least 680."
{{
  "rule_type": "user_condition",
  "attribute": "credit_score",
  "operator": ">=",
  "limit": 680,
  "unit": null,
  "bounds": null,
  "depends_on": null
}}

Rule: "The maximum coverage amount for any single policy shall not exceed $2,000,000."
{{
  "rule_type": "user_condition",
  "attribute": "coverage_amount",
  "operator": "<=",
  "limit": 2000000,
  "unit": "$",
  "bounds": null,
  "depends_on": null
}}

Rule: "The debt-to-income ratio shall not exceed 40%, or 45% if the applicant has a co-signer with a credit score above 750."
{{
  "rule_type": "user_condition",
  "attribute": "debt_to_income_ratio",
  "operator": "<=",
  "limit": 40,
  "unit": "%",
  "bounds": null,
  "depends_on": {{
    "attribute": "co_signer_credit_score",
    "condition": "above 750",
    "override_limit": 45
  }}
}}

Rule: "Processing Fee: A one-time fee of $500 per application, due upon submission."
{{
  "rule_type": "fee",
  "attribute": "processing_fee",
  "operator": null,
  "limit": 500,
  "unit": "$",
  "bounds": null,
  "depends_on": null
}}

Rule: "Late Payment Fee: If any scheduled payment is more than 15 days overdue, a fee of 2% of the overdue amount shall apply, subject to a minimum of $25 and a maximum of $500."
{{
  "rule_type": "fee",
  "attribute": "late_payment_fee",
  "operator": null,
  "limit": 2,
  "unit": "%",
  "bounds": {{"minimum": 25, "maximum": 500}},
  "depends_on": {{
    "attribute": "payment_overdue_days",
    "condition": "more than 15",
    "override_limit": null
  }}
}}

Rule: "No more than 25% of the total portfolio value shall consist of policies originating from any single state."
{{
  "rule_type": "portfolio_limit",
  "attribute": "portfolio_concentration",
  "operator": "<=",
  "limit": 25,
  "unit": "%",
  "bounds": null,
  "depends_on": null
}}

Rule: "The weighted average credit score across all policies in the portfolio shall not be less than 720."
{{
  "rule_type": "portfolio_limit",
  "attribute": "weighted_avg_credit_score",
  "operator": ">=",
  "limit": 720,
  "unit": null,
  "bounds": null,
  "depends_on": null
}}

IMPORTANT:
- Return ONLY a valid JSON object
- Do NOT include markdown code blocks
- Do NOT include explanations or preamble
- Do NOT return an array - return a single object
- All string values must be double-quoted
- All null values must be lowercase "null"
- Numbers should not have quotes
"""
def parse_sections(text):
    sections        = {}
    lines           = text.strip().split('\n')
    current_section = None
    current_content = []

    for line in lines:
        if re.match(r'SECTION \d+\.\d+', line.strip()):
            if current_section:
                sections[current_section] = '\n'.join(current_content)
            current_section = line.strip()
            current_content = []
        else:
            current_content.append(line)

    if current_section:
        sections[current_section] = '\n'.join(current_content)

    return sections

def split_into_rules(section_text):
    rules   = []
    pattern = r'\(([a-z]+|[ivx]+)\)\s+'
    parts   = re.split(pattern, section_text, flags=re.IGNORECASE)

    i = 1
    while i < len(parts) - 1:
        label   = parts[i].strip()
        content = parts[i+1].strip().replace('\n', ' ')
        content = re.sub(r'\s+', ' ', content)
        if content:
            rules.append({
                "label": label,
                "text" : content
            })
        i += 2

    return rules

def extract_rule_with_llm(sentence, rule_id, section_name):
    """
    Use LLM to extract structured rule from natural language text.
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{
                "role": "user",
                "content": EXTRACTION_PROMPT.format(
                    text=sentence,
                    rule_id=rule_id,
                    section=section_name
                )
            }],
            temperature=0
        )

        content = response.choices[0].message.content.strip()
        
        # Remove markdown code blocks if present
        content = content.replace("```json", "").replace("```", "").strip()
        
        result = json.loads(content)
        result["extraction_method"] = "llm"
        result["needs_review"]      = False
        return result

    except json.JSONDecodeError as e:
        print(f"  JSON parse error for {rule_id}: {e}")
        return None
    except Exception as e:
        print(f"  LLM error for {rule_id}: {e}")
        return None

def extract_rule(sentence, rule_id, section_name):
    """
    Extract rule using LLM.
    Falls back to needs_review if LLM fails.
    """
    result = extract_rule_with_llm(sentence, rule_id, section_name)

    if result:
        result["rule_id"]  = rule_id
        result["section"]  = section_name
        result["raw_text"] = sentence
    else:
        # LLM failed → flag for human review
        print(f"  Failed to extract {rule_id} → needs_review")
        result = {
            "rule_id"          : rule_id,
            "section"          : section_name,
            "raw_text"         : sentence,
            "extraction_method": "failed",
            "needs_review"     : True
        }

    return result

def process_document(name, text):
    sections  = parse_sections(text)
    all_rules = []

    for section_name, section_text in sections.items():
        rules = split_into_rules(section_text)
        for rule in rules:
            rule_id  = f"{name}.{rule['label']}"
            print(f"  Extracting {rule_id}...")
            extracted = extract_rule(
                rule["text"],
                rule_id,
                section_name
            )
            all_rules.append(extracted)

    return all_rules

if __name__ == "__main__":
    os.makedirs("output", exist_ok=True)
    all_rules = []

    for name, text in SAMPLES.items():
        print(f"\nProcessing {name}...")
        rules = process_document(name, text)
        all_rules.extend(rules)

        with open(f"output/{name}.json", "w") as f:
            json.dump(rules, f, indent=2)
        print(f"Saved {len(rules)} rules")

    matched   = sum(1 for r in all_rules if not r.get("needs_review"))
    unmatched = sum(1 for r in all_rules if r.get("needs_review"))

    print(f"\nTotal    : {len(all_rules)} rules")
    print(f"Extracted: {matched}")
    print(f"Failed   : {unmatched}")
    print(f"\nCheck output/ folder for results")