"use client";

import { useState, useRef, useEffect } from "react";
import { connectChat } from "@/lib/api";

export default function ChatInterface({
  sessionId,
  quickPrompts,
}: {
  sessionId: string;
  quickPrompts: string[];
}) {
  const [messages, setMessages] = useState<{ role: string; content: string; sources?: any[] }[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<{ send: (q: string) => void; close: () => void } | null>(null);

  useEffect(() => {
    const ws = connectChat(sessionId, (data) => {
      if (data.type === "chunk") {
        setMessages((prev) => {
          const last = prev[prev.length - 1];
          if (last && last.role === "assistant") {
            return [
              ...prev.slice(0, -1),
              { ...last, content: last.content + data.content }
            ];
          }
          return prev;
        });
      } else if (data.type === "done") {
        setStreaming(false);
        setMessages((prev) => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last) {
            last.sources = data.sources;
          }
          return updated;
        });
      } else if (data.type === "error") {
        setStreaming(false);
        setError(data.content);
      } else if (data.type === "closed") {
        setStreaming(false);
      }
    });

    wsRef.current = ws;

    return () => {
      ws.close();
    };
  }, [sessionId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = (question: string) => {
    if (!question.trim() || streaming) return;

    setMessages((prev) => [
      ...prev,
      { role: "user", content: question },
      { role: "assistant", content: "" },
    ]);
    setInput("");
    setStreaming(true);
    setError("");
    wsRef.current?.send(question);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(input);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-12rem)]">
      {quickPrompts.length > 0 && messages.length === 0 && (
        <div className="mb-4 space-y-2">
          <p className="text-xs font-medium text-ink-subtle uppercase tracking-wide">
            Quick Questions
          </p>
          <div className="flex flex-wrap gap-2">
            {quickPrompts.map((prompt) => (
              <button
                key={prompt}
                onClick={() => sendMessage(prompt)}
                className="px-3 py-1.5 text-xs bg-surface-1 border border-hairline text-ink-muted rounded-md hover:bg-surface-2 hover:border-hairline-strong transition-all"
              >
                {prompt}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="flex-1 overflow-y-auto space-y-4 scrollbar-thin pr-2">
        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[80%] rounded-lg px-4 py-3 ${
                msg.role === "user"
                  ? "bg-primary text-white"
                  : "bg-surface-1 border border-hairline text-ink"
              }`}
            >
              <p className="text-sm whitespace-pre-wrap leading-relaxed">
                {msg.content || (streaming && i === messages.length - 1 ? "..." : "")}
              </p>
              {msg.sources && msg.sources.length > 0 && (
                <details className="mt-2">
                  <summary className="text-xs text-ink-tertiary cursor-pointer hover:text-ink-subtle">
                    View sources ({msg.sources.length})
                  </summary>
                  <div className="mt-2 space-y-2">
                    {msg.sources.map((src, si) => (
                      <div key={si} className="text-xs bg-canvas border border-hairline rounded p-2 text-ink-muted font-mono">
                        <span className="text-ink-tertiary">Chunk {src.chunk_index}:</span>{" "}
                        {src.text_preview}...
                      </div>
                    ))}
                  </div>
                </details>
              )}
            </div>
          </div>
        ))}

        {error && (
          <div className="bg-surface-2 border border-hairline-strong text-semantic-danger rounded-md p-3 text-sm text-center">
            {error}
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={handleSubmit} className="mt-4 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about your contract..."
          disabled={streaming}
          className="flex-1 px-3 py-2 bg-surface-1 border border-hairline rounded-md text-ink text-sm placeholder:text-ink-tertiary focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary transition-all disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={streaming || !input.trim()}
          className={`px-4 py-2 rounded-md font-medium text-sm transition-all ${
            streaming || !input.trim()
              ? "bg-surface-2 text-ink-tertiary cursor-not-allowed"
              : "bg-primary text-white hover:bg-primary-hover"
          }`}
        >
          Send
        </button>
      </form>
    </div>
  );
}
