import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LegalEase — AI Contract Auditor",
  description: "Upload, audit, and understand your contracts with AI-powered analysis.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-canvas text-ink antialiased">
        {children}
      </body>
    </html>
  );
}
