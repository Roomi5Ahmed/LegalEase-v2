"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import RedlineDiffView from "@/components/RedlineDiffView";
import ClauseFlagCard from "@/components/ClauseFlagCard";
import FairnessScoreBadge from "@/components/FairnessScoreBadge";
import { getAuditResults, streamCounterClause, exportRedline, acceptFlag } from "@/lib/api";

export default function RedlinePage() {
  const router = useRouter();
  const params = useParams();
  const searchParams = useSearchParams();
  const sessionId = params.sessionId as string;
  const preselectFlagId = searchParams.get("flag");

  const [audit, setAudit] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [generatingId, setGeneratingId] = useState<string | null>(null);
  const [generatedClauses, setGeneratedClauses] = useState<Record<string, string>>({});
  const [acceptedFlags, setAcceptedFlags] = useState<Set<string>>(new Set());
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    getAuditResults(sessionId)
      .then((data) => {
        setAudit(data);
        setLoading(false);
        const accepted = new Set<string>();
        const generated: Record<string, string> = {};
        data.flags.forEach((f: any) => {
          if (f.user_accepted && f.counter_clause) {
            accepted.add(f.id);
            generated[f.id] = f.counter_clause;
          }
        });
        setAcceptedFlags(accepted);
        setGeneratedClauses(generated);
      })
      .catch(() => setLoading(false));
  }, [sessionId]);

  const handleGenerate = (flag: any) => {
    setGeneratingId(flag.id);
    setGeneratedClauses((prev) => ({ ...prev, [flag.id]: "" }));

    streamCounterClause(
      sessionId,
      flag.id,
      flag.clause_text,
      flag.clause_ref,
      audit.document_type,
      audit.jurisdiction,
      (chunk) => {
        setGeneratedClauses((prev) => ({
          ...prev,
          [flag.id]: (prev[flag.id] || "") + chunk,
        }));
      },
      (fullText) => {
        setGeneratingId(null);
      },
      () => {
        setGeneratingId(null);
      }
    );
  };

  const handleAccept = async (flagId: string) => {
    try {
      await acceptFlag(sessionId, flagId); // Sync with backend
      setAcceptedFlags((prev) => new Set(prev).add(flagId));
    } catch (err) {
      console.error("Failed to accept flag:", err);
      alert("Failed to save acceptance. Please try again.");
    }
  };
  
  const handleDismiss = (flagId: string) => {
    setGeneratedClauses((prev) => {
      const next = { ...prev };
      delete next[flagId];
      return next;
    });
  };

  const handleExport = async () => {
    setExporting(true);
    try {
      await exportRedline(sessionId);
    } catch {
      alert("Export failed. Please try again.");
    }
    setExporting(false);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-canvas flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  if (!audit) return null;

  const sortedFlags = [...audit.flags].sort((a, b) => {
    const order = { critical: 0, high: 1, medium: 2, low: 3 };
    return (order as any)[a.severity] - (order as any)[b.severity];
  });

  const canExport = acceptedFlags.size > 0;

  return (
    <main className="min-h-screen bg-canvas p-4">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <button
              onClick={() => router.push(`/audit/${sessionId}`)}
              className="text-sm text-primary hover:text-primary-hover transition-colors"
            >
              ← Back to Audit
            </button>
            <h1 className="text-xl font-semibold text-ink tracking-tight">
              Redline Editor
            </h1>
          </div>
          <div className="flex items-center gap-4">
            <FairnessScoreBadge score={audit.fairness_score} grade={audit.fairness_grade} />
            <button
              onClick={handleExport}
              disabled={!canExport || exporting}
              className={`py-2 px-4 rounded-md font-medium text-sm transition-all ${
                canExport && !exporting
                  ? "bg-semantic-success text-white hover:bg-semantic-success/90"
                  : "bg-surface-2 text-ink-tertiary cursor-not-allowed"
              }`}
            >
              {exporting ? "Exporting..." : `Export PDF (${acceptedFlags.size})`}
            </button>
          </div>
        </div>

        <div className="space-y-4">
          {sortedFlags.map((flag: any) => {
            const isGenerating = generatingId === flag.id;
            const hasGenerated = generatedClauses[flag.id];
            const isAccepted = acceptedFlags.has(flag.id);
            const isPreselected = preselectFlagId === flag.id;

            return (
              <div key={flag.id} className={isPreselected ? "ring-1 ring-primary rounded-lg" : ""}>
                {hasGenerated || isGenerating ? (
                  <RedlineDiffView
                    original={flag.clause_text}
                    replacement={generatedClauses[flag.id] || ""}
                    clauseRef={flag.clause_ref}
                    onAccept={() => handleAccept(flag.id)}
                    onDismiss={() => handleDismiss(flag.id)}
                    status={
                      isAccepted ? "accepted" : isGenerating ? "loading" : hasGenerated ? "ready" : "idle"
                    }
                  />
                ) : (
                  <ClauseFlagCard
                    flag={flag}
                    onFixClause={handleGenerate}
                  />
                )}
              </div>
            );
          })}
        </div>

        <p className="text-center text-xs text-ink-tertiary pt-4">
          LegalEase provides AI-assisted analysis for informational purposes only and does not constitute legal advice.
        </p>
      </div>
    </main>
  );
}
