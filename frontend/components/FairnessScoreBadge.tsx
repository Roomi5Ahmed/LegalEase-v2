const GRADE_COLORS: Record<string, string> = {
  A: "text-semantic-success",
  B: "text-semantic-success",
  C: "text-semantic-warning",
  D: "text-semantic-danger",
  F: "text-semantic-danger",
};

const GRADE_LABELS: Record<string, string> = {
  A: "Fair — standard industry terms",
  B: "Mostly fair — minor concerns",
  C: "Caution — several unfavorable clauses",
  D: "Risky — significant predatory language",
  F: "Dangerous — do not sign without legal review",
};

export default function FairnessScoreBadge({
  score,
  grade,
}: {
  score: number;
  grade: string;
}) {
  const colorClass = GRADE_COLORS[grade] || "text-ink-subtle";
  const label = GRADE_LABELS[grade] || "Unknown";

  return (
    <div className="flex items-center gap-4">
      <div className="w-16 h-16 rounded-lg bg-surface-2 border border-hairline flex flex-col items-center justify-center">
        <span className={`text-2xl font-semibold font-mono ${colorClass}`}>
          {grade}
        </span>
        <span className="text-xs text-ink-tertiary font-mono">{score}</span>
      </div>
      <div>
        <h3 className="text-sm font-medium text-ink">Fairness Score</h3>
        <p className="text-xs text-ink-subtle">{label}</p>
      </div>
    </div>
  );
}
