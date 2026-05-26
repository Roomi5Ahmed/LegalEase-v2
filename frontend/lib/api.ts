const API_BASE = `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1`;

function getSessionToken(): string | null {
  if (typeof window === "undefined") return null;
  let token = localStorage.getItem("session_token");
  if (!token) {
    token = crypto.randomUUID();
    localStorage.setItem("session_token", token);
  }
  return token;
}

async function apiFetch(path: string, options: RequestInit = {}) {
  const token = getSessionToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };
  if (token) {
    headers["X-Session-Token"] = token;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ error: { message: "Unknown error" } }));
    throw new Error(error.error?.message || `HTTP ${res.status}`);
  }

  return res;
}

export async function uploadDocument(file: File, documentType: string, jurisdiction: string) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("document_type", documentType);
  formData.append("jurisdiction", jurisdiction);

  const res = await apiFetch("/upload", {
    method: "POST",
    body: formData,
  });
  return res.json();
}

export async function getAuditStatus(sessionId: string) {
  const res = await apiFetch(`/audit/${sessionId}/status`);
  return res.json();
}

export async function getAuditResults(sessionId: string) {
  const res = await apiFetch(`/audit/${sessionId}`);
  return res.json();
}

export async function acceptFlag(sessionId: string, flagId: string) {
  await apiFetch(`/audit/${sessionId}/flags/${flagId}/accept`, {
    method: "POST",
  });
}

export async function getJurisdictions() {
  const res = await apiFetch("/jurisdictions");
  return res.json();
}

export async function getDocumentTypes() {
  const res = await apiFetch("/document-types");
  return res.json();
}

export async function exportRedline(sessionId: string) {
  const res = await apiFetch(`/export/${sessionId}/redline`, {
    method: "POST",
  });
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `legalease_redline_${sessionId}.pdf`;
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
}

export function streamCounterClause(
  sessionId: string,
  flagId: string,
  clauseText: string,
  clauseRef: string | null,
  documentType: string,
  jurisdiction: string,
  onChunk: (chunk: string) => void,
  onDone: (fullText: string) => void,
  onError: (error: Error) => void,
) {
  const token = getSessionToken();
  fetch(`${API_BASE}/audit/${sessionId}/counter-clause`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Session-Token": token || "",
    },
    body: JSON.stringify({
      flag_id: flagId,
      clause_text: clauseText,
      clause_ref: clauseRef,
      document_type: documentType,
      jurisdiction,
    }),
  }).then(async (response) => {
    if (!response.ok) {
      onError(new Error("Failed to generate counter-clause"));
      return;
    }

    const reader = response.body?.getReader();
    if (!reader) {
      onError(new Error("Streaming not supported"));
      return;
    }

    const decoder = new TextDecoder();
    let fullText = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const text = decoder.decode(value);
      const lines = text.split("\n");

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          const data = line.slice(6);
          if (data === "[DONE]") {
            onDone(fullText);
            return;
          }
          fullText += data;
          onChunk(data);
        }
      }
    }

    onDone(fullText);
  }).catch(onError);
}

export function connectChat(sessionId: string, onMessage: (data: any) => void) {
  const wsUrl = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";
  const ws = new WebSocket(`${wsUrl}/ws/chat/${sessionId}`);

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      onMessage(data);
    } catch {
      onMessage({ type: "error", content: "Failed to parse response" });
    }
  };

  ws.onerror = () => {
    onMessage({ type: "error", content: "Connection error" });
  };

  ws.onclose = () => {
    onMessage({ type: "closed" });
  };

  return {
    send: (question: string) => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ question }));
      }
    },
    close: () => ws.close(),
  };
}
