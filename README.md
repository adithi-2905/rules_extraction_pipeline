# Policy Rule Extraction Pipeline

Extract structured rules from natural language policy documents.

## Problem Statement

Policy documents contain business rules in natural language. Current process: analysts read documents and manually enter rules into a system.

## Architecture

```
Raw Policy Document
         ↓
    [Regex Parser]
  Parse sections + split rules
         ↓
   Individual Rules
         ↓
   [LLM Extractor]
  Extract to structured JSON
         ↓
  [Normalize + Map]
  Add metrics + lifecycle + relationships
         ↓
  Structured Rules Database
```

### Components

**Extract (LLM)**
- Input: Individual rule text
- Process: Send to LLM, parse JSON response
- Output: {rule_type, attribute, operator, limit, unit, bounds, depends_on}

**Normalize (Computed Metrics)**
- Input: Extracted rules
- Process: Add formulas for conditional rules
- Output: Rules with computed_metric field

**Relationships (Lifecycle Mapping)**
- Input: All extracted rules
- Process: Organize by when they fire in policy flow
- Output: Lifecycle stages + cross-rule dependencies

## Design Decisions

### Extraction Method: LLM vs Alternatives

**Regex approach**
- Cost: $0
- Problem: Breaks when document format changes (new vendor, updated compliance handbook)
- Maintenance: Each new format variant requires new pattern

**Machine Learning**
- Cost: $0 after training
- Problem: Needs labeled training data first (who labels it?)
- Applicability: Only works for document types with training data

**LLM approach**
- Cost: $0.0001 per rule
- Handles: Insurance policies, vendor contracts, compliance docs with same logic
- Trade: Accept API cost to avoid pattern maintenance and handle variance

Chose LLM. Document formats vary enough that regex maintenance is higher cost than API calls.

### Scaling Strategy: Rule-wise vs Document-wise

**Document-wise (batch LLM)**
- Send 5-10 rules per API call
- Cost for 1M documents: $170

**Rule-wise (template library)**
- Extract unique patterns once
- Deduplicate to ~50-100 rules
- LLM processes unique rules only
- Regex applies templates to all documents
- Cost: $0.01

Rule-wise works if documents repeat patterns. Insurance policies from same insurer use same rules. Vendor contracts from same vendor follow same format.

### Lifecycle Stages

Rules fire at different points in policy flow:

```
pre_decision    → $500 processing fee (on submission)
eligibility     → credit score >= 680 (individual checks)
portfolio       → avg credit score >= 720 (after policy added)
active_policy   → 0.35% annual fee (ongoing)
event_triggered → 2% late fee if >15 days overdue (on event)
```

Processing fee fires before eligibility check. This matters: rejected applicants still pay $500. Stage order affects business logic.

### Computed Metrics

Natural language rules need executable formulas:

```
Rule: "DTI shall not exceed 40%, or 45% if co-signer score > 750"

Computed:
  formula = "45 if co_signer_credit_score > 750 else 40"
  depends_on = ["debt_to_income_ratio", "co_signer_credit_score"]
```

Bridges gap between policy language and business logic.

## Data Schema

```json
{
  "rule_id": "sample1.a",
  "rule_type": "user_condition | portfolio_limit | fee",
  "attribute": "credit_score",
  "operator": ">= | <= | > | < | == | null",
  "limit": 680,
  "unit": "% | $ | days | months | null",
  "bounds": {"minimum": null, "maximum": null},
  "depends_on": {"attribute": "co_signer_credit_score", "condition": "above 750", "override_limit": 45},
  "computed_metric": {"name": "...", "formula": "...", "depends_on": [...]}
}
```

## Implementation

**extract.py**
- parse_sections(): Split by SECTION markers
- split_into_rules(): Split by (a), (b), (i) labels
- extract_rule_with_llm(): Call LLM, parse JSON response
- process_document(): Orchestrate extraction

**config.py**
- SAMPLES: Sample policy documents
- LIFECYCLE_STAGES: Stage definitions + rule mappings

**normalize.py**
- add_computed_metrics(): Inject formulas for conditional rules

**relationships.py**
- build_lifecycle(): Map rules to stages
- RELATIONSHIPS: Cross-rule dependencies

**evaluate.py**
- compute_metrics(): Precision/recall against ground truth

**main.py**
- Orchestrator: Run pipeline steps 1-3

## Evaluation

Current approach: LLM generates extraction + ground truth (prototype limitation).

Production approach: Use analyst historical entries as ground truth. Restructure via ETL (no LLM needed).

Metrics:
- type_match: attribute + rule_type correct
- full_match: attribute + rule_type + limit correct

## Limitations

- No logging
- No caching (reprocesses same document types)
- No async processing
- No database (outputs JSON files)
- No monitoring/quality tracking
- No unit tests# rules_extraction_pipeline
