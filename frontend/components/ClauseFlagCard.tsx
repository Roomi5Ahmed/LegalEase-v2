"use client";

import { useState } from "react";

const SEVERITY_COLORS: Record<string, string> = {
  critical: "bg-semantic-danger/10 text-semantic-danger border-semantic-danger/20",
  high: "bg-semantic-warning/10 text-semantic-warning border-semantic-warning/20",
  medium: "bg-ink-muted/10 text-ink-muted border-ink-muted/20",
  low: "bg-ink-subtle/10 text-ink-subtle border-ink-subtle/20",
};

export default function ClauseFlagCard({
  flag,
  onFixClause,
}: {
  flag: any;
  onFixClause?: (flag: any) => void;
}) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="bg-surface-1 border border-hairline rounded-lg overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full p-4 text-left flex items-start gap-3 hover:bg-surface-2 transition-colors"
      >
        <div className="flex-1 space-y-1">
          <div className="flex items-center gap-2 flex-wrap">
            <span
              className={`text-xs font-medium px-2 py-0.5 rounded-full border ${
                SEVERITY_COLORS[flag.severity] || "bg-surface-2 text-ink-subtle border-hairline"
              }`}
            >
              {flag.severity.toUpperCase()}
            </span>
            {flag.jurisdiction_void && (
              <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-primary/10 text-primary border-primary/20">
                ⚖️ Likely Unenforceable
              </span>
            )}
            <span className="text-xs text-ink-tertiary font-mono">
              {flag.flag_type.replace(/_/g, " ")}
            </span>
          </div>
          <p className="text-ink text-sm leading-relaxed">{flag.plain_english}</p>
        </div>
        <svg
          className={`w-4 h-4 text-ink-tertiary transition-transform ${expanded ? "rotate-180" : ""}`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {expanded && (
        <div className="px-4 pb-4 border-t border-hairline pt-3 space-y-3">
          <div className="bg-canvas border border-hairline rounded-md p-3">
            <p className="text-xs text-ink-tertiary font-medium mb-1 uppercase tracking-wide">
              Original Clause
            </p>
            <p className="text-sm text-ink-muted italic leading-relaxed">{flag.clause_text}</p>
            {flag.clause_ref && (
              <p className="text-xs text-ink-tertiary font-mono mt-2">
                Ref: {flag.clause_ref}
              </p>
            )}
          </div>

          {(flag.severity === "critical" || flag.severity === "high") && onFixClause && (
            <button
              onClick={() => onFixClause(flag)}
              className="w-full py-2 px-4 rounded-md font-medium text-sm bg-primary text-white hover:bg-primary-hover transition-all"
            >
              Fix This Clause
            </button>
          )}
        </div>
      )}
    </div>
  );
}
