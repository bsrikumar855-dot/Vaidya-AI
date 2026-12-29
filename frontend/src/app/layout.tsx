import type { Metadata } from "next";
import { GeistMono } from "geist/font/mono";
import { GeistSans } from "geist/font/sans";
import type { ReactNode } from "react";
import { ResearchNotice } from "@/components/clinical/research-notice";
import { getPreferences } from "@/lib/preferences";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Vaidya AI: Intelligence backed by evidence", template: "%s | Vaidya AI" },
  description: "Evidence-first clinical intelligence for research and education.",
  robots: { index: false },
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  const { theme } = await getPreferences();
  return (
    <html
      lang="en"
      data-theme={theme ?? undefined}
      className={`${GeistSans.variable} ${GeistMono.variable}`}
    >
      <body className="flex min-h-dvh flex-col font-sans antialiased">
        <a
          href="#main"
          className="sr-only z-50 rounded-md bg-primary px-4 py-2 text-on-primary focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
        >
          Skip to content
        </a>
        <ResearchNotice />
        {children}
      </body>
    </html>
  );
}
