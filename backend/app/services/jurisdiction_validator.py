from app.data.jurisdictions import JURISDICTIONS

UNENFORCEABLE_PATTERNS = {
    "CCPA": [
        "sell personal information without consent",
        "waive CCPA rights",
        "opt-out of data sale requires",
    ],
    "CA_RENT_CONTROL_ACT": [
        "rent increase exceeds",
        "waive rent control protections",
        "landlord may enter without notice",
    ],
    "CA_LABOR_CODE_925": [
        "dispute resolved outside California",
        "apply law of another state",
        "non-compete extends beyond employment",
    ],
    "GDPR": [
        "process data without lawful basis",
        "transfer data outside EU without safeguards",
        "waive right to data portability",
        "waive right to erasure",
    ],
    "UK_GDPR": [
        "process data without lawful basis",
        "waive subject access request",
    ],
    "CONSUMER_RIGHTS_ACT_2015": [
        "exclude liability for death or personal injury",
        "unfair terms causing significant imbalance",
    ],
    "NYC_RENT_STABILIZATION": [
        "waive rent stabilization rights",
        "rent increase exceeds guidelines",
    ],
    "NY_SHIELD_ACT": [
        "waive data breach notification",
        "unreasonable data security practices",
    ],
    "DELHI_RENT_CONTROL_ACT": [
        "eviction without court order",
        "rent increase without notice",
    ],
    "IT_ACT_2000": [
        "waive data protection under IT Act",
        "unauthorized data collection",
    ],
    "FTC_ACT": [
        "unfair or deceptive practice",
        "hidden mandatory fees",
    ],
    "FCRA": [
        "use credit report without consent",
        "adverse action without notice",
    ],
    "ECPA": [
        "monitor communications without consent",
        "intercept electronic communications",
    ],
}


def check_jurisdiction_void(clause_text: str, jurisdiction: str) -> bool:
    jurisdiction_data = JURISDICTIONS.get(jurisdiction, JURISDICTIONS["federal_usa"])
    frameworks = jurisdiction_data["frameworks"]

    clause_lower = clause_text.lower()

    for framework in frameworks:
        patterns = UNENFORCEABLE_PATTERNS.get(framework, [])
        for pattern in patterns:
            if pattern.lower() in clause_lower:
                return True

    return False
