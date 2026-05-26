"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import JurisdictionSelector from "@/components/JurisdictionSelector";
import DocumentTypeSelector from "@/components/DocumentTypeSelector";
import { uploadDocument, getJurisdictions, getDocumentTypes } from "@/lib/api";

export default function Home() {
  const router = useRouter();
  const [jurisdictions, setJurisdictions] = useState<any[]>([]);
  const [documentTypes, setDocumentTypes] = useState<any[]>([]);
  const [selectedJurisdiction, setSelectedJurisdiction] = useState("");
  const [selectedDocType, setSelectedDocType] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getJurisdictions().then(setJurisdictions).catch(() => {});
    getDocumentTypes().then(setDocumentTypes).catch(() => {});
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) {
      if (f.size > 10 * 1024 * 1024) {
        setError("File exceeds 10 MB limit.");
        return;
      }
      const ext = f.name.split(".").pop()?.toLowerCase();
      if (!["pdf", "docx", "txt"].includes(ext || "")) {
        setError("Only PDF, DOCX, and TXT files are supported.");
        return;
      }
      setFile(f);
      setError("");
    }
  };

  const handleUpload = async () => {
    if (!file || !selectedDocType || !selectedJurisdiction) return;

    setUploading(true);
    setError("");

    try {
      const result = await uploadDocument(file, selectedDocType, selectedJurisdiction);
      router.push(`/audit/${result.session_id}/processing`);
    } catch (err: any) {
      setError(err.message || "Upload failed.");
      setUploading(false);
    }
  };

  const canUpload = file && selectedDocType && selectedJurisdiction && !uploading;

  return (
    <main className="min-h-screen bg-canvas flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-2xl space-y-8">
        <div className="text-center space-y-2">
          <h1 className="text-4xl font-semibold tracking-tight text-ink">
            LegalEase
          </h1>
          <p className="text-ink-muted text-base">
            AI-powered contract intelligence. Audit, redline, and query your documents.
          </p>
        </div>

        <div className="bg-surface-1 border border-hairline rounded-lg p-6 space-y-6">
          <div className="space-y-2">
            <label className="text-xs font-medium text-ink-subtle uppercase tracking-wide">
              Document Type
            </label>
            <DocumentTypeSelector
              types={documentTypes}
              selected={selectedDocType}
              onChange={setSelectedDocType}
            />
          </div>

          <div className="space-y-2">
            <label className="text-xs font-medium text-ink-subtle uppercase tracking-wide">
              Jurisdiction
            </label>
            <JurisdictionSelector
              jurisdictions={jurisdictions}
              selected={selectedJurisdiction}
              onChange={setSelectedJurisdiction}
            />
          </div>

          <div className="space-y-2">
            <label className="text-xs font-medium text-ink-subtle uppercase tracking-wide">
              Upload Document
            </label>
            <div
              className={`border border-dashed rounded-md p-8 text-center transition-colors ${
                file
                  ? "border-primary bg-surface-2"
                  : "border-hairline hover:border-hairline-strong bg-canvas"
              }`}
            >
              <input
                type="file"
                accept=".pdf,.docx,.txt"
                onChange={handleFileChange}
                className="hidden"
                id="file-upload"
              />
              <label htmlFor="file-upload" className="cursor-pointer block">
                {file ? (
                  <div className="text-ink font-mono text-sm">{file.name}</div>
                ) : (
                  <div className="space-y-1">
                    <div className="text-ink-subtle text-sm">
                      Click to upload or drag and drop
                    </div>
                    <div className="text-ink-tertiary text-xs">
                      PDF, DOCX, or TXT (max 10 MB)
                    </div>
                  </div>
                )}
              </label>
            </div>
          </div>

          {error && (
            <div className="bg-surface-2 border border-hairline-strong text-semantic-danger rounded-md p-3 text-sm">
              {error}
            </div>
          )}

          <button
            onClick={handleUpload}
            disabled={!canUpload}
            className={`w-full py-2 px-4 rounded-md font-medium text-sm transition-all ${
              canUpload
                ? "bg-primary text-white hover:bg-primary-hover"
                : "bg-surface-2 text-ink-tertiary cursor-not-allowed"
            }`}
          >
            {uploading ? "Uploading..." : "Audit Document"}
          </button>
        </div>

        <p className="text-center text-xs text-ink-tertiary">
          LegalEase provides AI-assisted analysis for informational purposes only and does not constitute legal advice.
        </p>
      </div>
    </main>
  );
}
