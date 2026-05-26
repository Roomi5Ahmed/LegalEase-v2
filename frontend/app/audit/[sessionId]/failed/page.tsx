"use client";

import { useRouter } from "next/navigation";

export default function FailedPage() {
  const router = useRouter();

  return (
    <main className="min-h-screen bg-canvas flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="bg-surface-1 border border-hairline rounded-lg p-8 space-y-4 text-center">
          <div className="w-12 h-12 rounded-full bg-surface-2 border border-hairline-strong flex items-center justify-center mx-auto">
            <span className="text-semantic-warning text-xl">!</span>
          </div>
          <div className="space-y-1">
            <h2 className="text-lg font-semibold text-ink tracking-tight">
              Audit Failed
            </h2>
            <p className="text-ink-subtle text-sm">
              Something went wrong while processing your document. Please try again.
            </p>
          </div>
          <button
            onClick={() => router.push("/")}
            className="w-full py-2 px-4 rounded-md font-medium text-sm bg-primary text-white hover:bg-primary-hover transition-all"
          >
            Return to Upload
          </button>
        </div>
      </div>
    </main>
  );
}
