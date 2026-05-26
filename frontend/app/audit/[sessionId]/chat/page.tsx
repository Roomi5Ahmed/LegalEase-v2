"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import ChatInterface from "@/components/ChatInterface";
import { getAuditResults } from "@/lib/api";

export default function ChatPage() {
  const router = useRouter();
  const params = useParams();
  const sessionId = params.sessionId as string;
  const [quickPrompts, setQuickPrompts] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAuditResults(sessionId)
      .then((data) => {
        fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1/document-types`)
          .then((r) => r.json())
          .then((types) => {
            const docType = types.find((t: any) => t.id === data.document_type);
            if (docType) {
              setQuickPrompts(docType.quick_prompts);
            }
          })
          .catch(() => {});
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [sessionId]);

  if (loading) {
    return (
      <div className="min-h-screen bg-canvas flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  return (
    <main className="min-h-screen bg-canvas p-4">
      <div className="max-w-4xl mx-auto space-y-4">
        <div className="space-y-1">
          <button
            onClick={() => router.push(`/audit/${sessionId}`)}
            className="text-sm text-primary hover:text-primary-hover transition-colors"
          >
            ← Back to Audit
          </button>
          <h1 className="text-xl font-semibold text-ink tracking-tight">
            Chat with Your Contract
          </h1>
        </div>
        <div className="bg-surface-1 border border-hairline rounded-lg p-4">
          <ChatInterface sessionId={sessionId} quickPrompts={quickPrompts} />
        </div>
        <p className="text-center text-xs text-ink-tertiary">
          LegalEase provides AI-assisted analysis for informational purposes only and does not constitute legal advice.
        </p>
      </div>
    </main>
  );
}
