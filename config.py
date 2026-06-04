import re

SAMPLES = {
    "sample1": """SECTION 5.1 ELIGIBILITY CRITERIA:

(a) Each applicant must have a credit score of at least 680.
(b) The maximum coverage amount for any single policy shall not
    exceed $2,000,000.
(c) The applicant must have a credit score of at least 680, provided that
    no more than 15% of the total portfolio value may consist of
    policies for applicants with credit scores between 680 and 700.
(d) The debt-to-income ratio shall not exceed 40%, or 45% if the
    applicant has a co-signer with a credit score above 750.
(e) The applicant must not have any payment more than 30 days overdue
    as of the Review Date.
(f) The applicant must reside in the United States or its territories.
(g) No applicant shall have an annual income below $35,000, unless the
    applicant is enrolled in an approved assistance program, in which
    case the minimum income shall be $25,000.""",

    "sample2": """SECTION 7.3 PORTFOLIO CONCENTRATION LIMITS:

(i)   No more than 25% of the total portfolio value shall consist
      of policies originating from any single state.
(ii)  No more than 10% of the total portfolio value shall consist
      of policies with a coverage amount exceeding $1,500,000.
(iii) The weighted average credit score across all policies in the
      portfolio shall not be less than 720.
(iv)  No more than 5% of the total portfolio value shall consist
      of policies where the primary applicant is under 25 years of age.
(v)   The weighted average debt-to-income ratio shall not exceed 35%.""",

    "sample3": """SECTION 12.2 FEES AND CHARGES:

(a) Processing Fee: A one-time fee of $500 per application, due upon
    submission.
(b) Annual Service Fee: 0.35% per annum of the outstanding coverage
    amount, payable monthly.
(c) Late Payment Fee: If any scheduled payment is more than 15 days
    overdue, a fee of 2% of the overdue amount shall apply, subject
    to a minimum of $25 and a maximum of $500.
(d) Early Termination Fee: If the policy is cancelled within the first
    24 months, the applicant shall pay a fee equal to 3 months of the
    annual service fee.
(e) Reinstatement Fee: $250 if the policy is reinstated after a lapse
    of more than 60 days."""
}

LIFECYCLE_STAGES = {
    "pre_decision": {
        "description": "triggered on submission before any checks",
        "sections": ["sample3.a"]
    },
    "eligibility": {
        "description": "individual applicant must satisfy all",
        "sections": ["sample1.a", "sample1.b", "sample1.c",
                     "sample1.d", "sample1.e", "sample1.f", "sample1.g"]
    },
    "portfolio": {
        "description": "portfolio limits must hold after policy added",
        "sections": ["sample2.i", "sample2.ii", "sample2.iii",
                     "sample2.iv", "sample2.v"]
    },
    "active_policy": {
        "description": "ongoing fees during active policy",
        "sections": ["sample3.b"]
    },
    "event_triggered": {
        "description": "fees triggered by specific events",
        "sections": ["sample3.c", "sample3.d", "sample3.e"],
        "triggers": {
            "sample3.c": "payment > 15 days overdue",
            "sample3.d": "policy cancelled within 24 months",
            "sample3.e": "policy lapsed > 60 days"
        }
    }
}