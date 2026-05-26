"use client";

import { useState } from "react";

export default function RedlineDiffView({
  original,
  replacement,
  clauseRef,
  onAccept,
  onDismiss,
  status,
}: {
  original: string;
  replacement: string;
  clauseRef?: string;
  onAccept: () => void;
  onDismiss: () => void;
  status: "idle" | "loading" | "ready" | "accepted";
}) {
  const [editing, setEditing] = useState(false);
  const [editText, setEditText] = useState(replacement);

  return (
    <div className="bg-surface-1 border border-hairline rounded-lg overflow-hidden">
      {clauseRef && (
        <div className="bg-surface-2 px-4 py-2 border-b border-hairline">
          <span className="text-xs font-mono text-ink-subtle">{clauseRef}</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-hairline">
        <div className="p-4 bg-canvas">
          <p className="text-xs font-medium text-ink-tertiary uppercase tracking-wide mb-2">
            Original
          </p>
          <p className="text-sm text-ink-muted whitespace-pre-wrap leading-relaxed">
            {original}
          </p>
        </div>

        <div className="p-4 bg-surface-2">
          <p className="text-xs font-medium text-semantic-success uppercase tracking-wide mb-2">
            Suggested Replacement
          </p>
          {editing ? (
            <textarea
              value={editText}
              onChange={(e) => setEditText(e.target.value)}
              className="w-full h-40 text-sm p-3 bg-canvas border border-hairline rounded-md text-ink resize-none focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary transition-all"
            />
          ) : (
            <p className="text-sm text-ink whitespace-pre-wrap leading-relaxed">
              {replacement}
            </p>
          )}
        </div>
      </div>

      {status === "loading" && (
        <div className="px-4 py-3 bg-surface-2 border-t border-hairline flex items-center gap-2">
          <div className="w-4 h-4 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
          <span className="text-sm text-ink-subtle">Generating counter-clause...</span>
        </div>
      )}

      {status === "ready" && (
        <div className="px-4 py-3 bg-surface-2 border-t border-hairline flex gap-2">
          <button
            onClick={onAccept}
            className="flex-1 py-2 px-4 rounded-md font-medium text-sm bg-semantic-success text-white hover:bg-semantic-success/90 transition-all"
          >
            Accept
          </button>
          <button
            onClick={() => setEditing(!editing)}
            className="flex-1 py-2 px-4 rounded-md font-medium text-sm bg-surface-1 border border-hairline text-ink hover:bg-surface-3 transition-all"
          >
            Edit
          </button>
          <button
            onClick={onDismiss}
            className="flex-1 py-2 px-4 rounded-md font-medium text-sm bg-surface-1 border border-hairline text-ink-subtle hover:bg-surface-3 transition-all"
          >
            Dismiss
          </button>
        </div>
      )}

      {status === "accepted" && (
        <div className="px-4 py-3 bg-semantic-success/10 border-t border-semantic-success/20 text-center">
          <span className="text-sm font-medium text-semantic-success">
            Accepted — will be included in export
          </span>
        </div>
      )}
    </div>
  );
}
