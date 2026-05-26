export default function CostImpactCard({
  costItems,
  estimatedMaxExposure,
}: {
  costItems: any[];
  estimatedMaxExposure: number;
}) {
  if (costItems.length === 0) return null;

  return (
    <div className="bg-surface-1 border border-hairline rounded-lg p-4 space-y-3">
      <h3 className="text-sm font-medium text-ink-subtle uppercase tracking-wide">
        Worst-Case Financial Scenario
      </h3>
      <div className="space-y-2">
        {costItems.map((item, i) => (
          <div key={i} className="flex justify-between text-sm">
            <span className="text-ink-muted">
              {item.penalty_type.replace(/_/g, " ")}
              {item.clause_ref && (
                <span className="text-ink-tertiary ml-1 font-mono">
                  ({item.clause_ref})
                </span>
              )}
            </span>
            <span className="font-mono text-ink">
              {item.currency} {item.amount.toFixed(2)}
            </span>
          </div>
        ))}
      </div>
      <div className="pt-2 border-t border-hairline flex justify-between">
        <span className="text-xs font-medium text-ink-subtle uppercase tracking-wide">
          Estimated Maximum Exposure
        </span>
        <span className="font-mono text-sm text-semantic-danger">
          {costItems[0]?.currency || "USD"} {estimatedMaxExposure.toFixed(2)}+
        </span>
      </div>
    </div>
  );
}
