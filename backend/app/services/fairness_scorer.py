SEVERITY_WEIGHTS = {
    "critical": 25,
    "high": 15,
    "medium": 8,
    "low": 3,
}

GRADE_THRESHOLDS = [
    (85, "A", "Fair — standard industry terms"),
    (70, "B", "Mostly fair — minor concerns"),
    (50, "C", "Caution — several unfavorable clauses"),
    (30, "D", "Risky — significant predatory language"),
    (0, "F", "Dangerous — do not sign without legal review"),
]


def calculate_fairness_score(flags: list[dict], total_clauses_estimate: int = 20) -> tuple[int, str, str]:
    if not flags:
        return 100, "A", "Fair — standard industry terms"

    raw_penalty = sum(SEVERITY_WEIGHTS.get(f["severity"], 0) for f in flags)

    density_ratio = len(flags) / max(total_clauses_estimate, 1)
    density_multiplier = 1.0 + (density_ratio * 0.5)

    adjusted_penalty = raw_penalty * density_multiplier

    score = max(0, min(100, int(100 - adjusted_penalty)))

    grade = "F"
    description = GRADE_THRESHOLDS[-1][2]
    for threshold, g, desc in GRADE_THRESHOLDS:
        if score >= threshold:
            grade = g
            description = desc
            break

    return score, grade, description
