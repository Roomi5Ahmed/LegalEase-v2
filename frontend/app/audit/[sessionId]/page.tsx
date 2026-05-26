"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import FairnessScoreBadge from "@/components/FairnessScoreBadge";
import CostImpactCard from "@/components/CostImpactCard";
import ClauseFlagCard from "@/components/ClauseFlagCard";
import { getAuditResults } from "@/lib/api";

export default function AuditPage() {
  const router = useRouter();
  const params = useParams();
  const sessionId = params.sessionId as string;
  const [audit, setAudit] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getAuditResults(sessionId)
      .then((data) => {
        setAudit(data);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, [sessionId]);

  if (loading) {
    return (
      <div className="min-h-screen bg-canvas flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-canvas flex items-center justify-center p-4">
        <div className="bg-surface-1 border border-hairline-strong rounded-lg p-6 text-semantic-danger text-sm max-w-md">
          {error}
        </div>
      </div>
    );
  }

  if (!audit) return null;

  const sortedFlags = [...audit.flags].sort((a, b) => {
    const order = { critical: 0, high: 1, medium: 2, low: 3 };
    return (order as any)[a.severity] - (order as any)[b.severity];
  });

  return (
    <main className="min-h-screen bg-canvas p-4">
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="bg-surface-1 border border-hairline rounded-lg p-6">
          <div className="flex items-center justify-between mb-4">
            <div className="space-y-1">
              <h1 className="text-xl font-semibold text-ink tracking-tight">
                {audit.document_name}
              </h1>
              <p className="text-sm text-ink-subtle font-mono">
                {audit.document_type.replace(/_/g, " ")} · {audit.jurisdiction.replace(/_/g, " ")}
              </p>
            </div>
            <FairnessScoreBadge score={audit.fairness_score} grade={audit.fairness_grade} />
          </div>
        </div>

        {audit.cost_items.length > 0 && (
          <CostImpactCard
            costItems={audit.cost_items}
            estimatedMaxExposure={audit.estimated_max_exposure}
          />
        )}

        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-medium text-ink-subtle uppercase tracking-wide">
              Flagged Clauses ({sortedFlags.length})
            </h2>
          </div>
          <div className="space-y-3">
            {sortedFlags.map((flag: any) => (
              <ClauseFlagCard
                key={flag.id}
                flag={flag}
                onFixClause={() => router.push(`/audit/${sessionId}/redline?flag=${flag.id}`)}
              />
            ))}
          </div>
        </div>

        <div className="flex gap-3 pt-4">
          <button
            onClick={() => router.push(`/audit/${sessionId}/redline`)}
            className="flex-1 py-2 px-4 rounded-md font-medium text-sm bg-primary text-white hover:bg-primary-hover transition-all"
          >
            Open Redline Editor
          </button>
          <button
            onClick={() => router.push(`/audit/${sessionId}/chat`)}
            className="flex-1 py-2 px-4 rounded-md font-medium text-sm bg-surface-1 border border-hairline text-ink hover:bg-surface-2 transition-all"
          >
            Chat with Contract
          </button>
        </div>

        <p className="text-center text-xs text-ink-tertiary pt-4">
          LegalEase provides AI-assisted analysis for informational purposes only and does not constitute legal advice.
        </p>
      </div>
    </main>
  );
}
