"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { getAuditStatus } from "@/lib/api";

const STAGES = [
  "Extracting text",
  "Detecting clauses",
  "Calculating score",
  "Building chat index",
];

export default function ProcessingPage() {
  const router = useRouter();
  const params = useParams();
  const sessionId = params.sessionId as string;
  const [currentStage, setCurrentStage] = useState(0);
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const poll = setInterval(async () => {
      try {
        const status = await getAuditStatus(sessionId);
        if (status.status === "complete") {
          clearInterval(poll);
          router.push(`/audit/${sessionId}`);
        } else if (status.status === "failed") {
          clearInterval(poll);
          router.push(`/audit/${sessionId}/failed`);
        }
      } catch {
        // polling error, keep trying
      }
    }, 2000);

    return () => clearInterval(poll);
  }, [sessionId, router]);

  useEffect(() => {
    if (elapsed > 5 && currentStage < 1) setCurrentStage(1);
    if (elapsed > 12 && currentStage < 2) setCurrentStage(2);
    if (elapsed > 18 && currentStage < 3) setCurrentStage(3);
  }, [elapsed, currentStage]);

  return (
    <main className="min-h-screen bg-canvas flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="bg-surface-1 border border-hairline rounded-lg p-8 space-y-6">
          <div className="text-center space-y-2">
            <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin mx-auto"></div>
            <h2 className="text-lg font-semibold text-ink tracking-tight">
              Analyzing Your Document
            </h2>
            <p className="text-ink-subtle text-sm">
              Estimated ~20 seconds
            </p>
          </div>

          <div className="space-y-3">
            {STAGES.map((stage, i) => (
              <div key={stage} className="flex items-center gap-3">
                <div
                  className={`w-5 h-5 rounded-full flex items-center justify-center text-xs font-medium transition-all ${
                    i < currentStage
                      ? "bg-semantic-success text-white"
                      : i === currentStage
                      ? "bg-primary text-white"
                      : "bg-surface-2 text-ink-tertiary"
                  }`}
                >
                  {i < currentStage ? "✓" : i + 1}
                </div>
                <span
                  className={`text-sm ${
                    i <= currentStage ? "text-ink" : "text-ink-tertiary"
                  }`}
                >
                  {stage}
                </span>
              </div>
            ))}
          </div>

          <div className="text-center text-xs text-ink-tertiary font-mono">
            Elapsed: {elapsed}s
          </div>
        </div>
      </div>
    </main>
  );
}
