JURISDICTIONS = {
    "california_usa": {
        "label": "California, USA",
        "country": "USA",
        "frameworks": ["CCPA", "CA_RENT_CONTROL_ACT", "CA_LABOR_CODE_925"],
    },
    "new_york_usa": {
        "label": "New York, USA",
        "country": "USA",
        "frameworks": ["NYC_RENT_STABILIZATION", "NY_SHIELD_ACT"],
    },
    "european_union": {
        "label": "European Union",
        "country": "EU",
        "frameworks": ["GDPR"],
    },
    "united_kingdom": {
        "label": "United Kingdom",
        "country": "UK",
        "frameworks": ["UK_GDPR", "CONSUMER_RIGHTS_ACT_2015"],
    },
    "delhi_ncr_india": {
        "label": "Delhi NCR, India",
        "country": "India",
        "frameworks": ["DELHI_RENT_CONTROL_ACT", "IT_ACT_2000", "DPDP_ACT_2023"],
    },
    "federal_usa": {
        "label": "Federal USA (Default)",
        "country": "USA",
        "frameworks": ["FTC_ACT", "FCRA", "ECPA"],
    },
}

DOCUMENT_TYPES = {
    "apartment_lease": {
        "label": "Apartment Lease",
        "description": "Residential rental agreements and lease contracts",
        "quick_prompts": [
            "How do I terminate this lease early?",
            "What are the rules around raising my rent?",
            "How much notice must they give before entering my unit?",
            "What happens to my security deposit if I leave early?",
        ],
    },
    "employment_contract": {
        "label": "Employment Contract",
        "description": "Job offer letters, employment agreements, and offer packages",
        "quick_prompts": [
            "Does this non-compete prevent me from freelancing?",
            "Who owns work I create outside of office hours?",
            "Can they change my salary without notice?",
            "What severance am I entitled to?",
        ],
    },
    "saas_tos": {
        "label": "SaaS / Software ToS",
        "description": "Software service terms, platform agreements, and subscription contracts",
        "quick_prompts": [
            "Can they change the price without notifying me?",
            "What happens to my data if I cancel?",
            "What happens if my data gets breached?",
            "Can they terminate my account without warning?",
        ],
    },
    "freelance_agreement": {
        "label": "Freelance / Service Agreement",
        "description": "Independent contractor agreements and service contracts",
        "quick_prompts": [
            "What are the payment terms and late payment protections?",
            "Who owns the intellectual property I create?",
            "Is there a kill fee if the project is cancelled?",
            "Are there unlimited revision clauses?",
        ],
    },
    "general": {
        "label": "General / Unknown",
        "description": "Any other legal document or contract type",
        "quick_prompts": [
            "What are the termination conditions?",
            "Are there any automatic renewal clauses?",
            "What are my dispute resolution options?",
            "What fees are not listed in the headline price?",
        ],
    },
}
