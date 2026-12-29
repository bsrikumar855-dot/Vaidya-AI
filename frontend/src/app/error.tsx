"use client";

import { Button } from "@/components/ui/button";

export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <main id="main" className="px-4 py-16 md:px-10">
      <h1 className="text-3xl font-semibold tracking-tight">This page could not be shown</h1>
      <p className="mt-3 max-w-prose text-muted">
        Something failed while building the page. Try again; if it keeps failing, report the
        reference{error.digest ? ` ${error.digest}` : " and the time"}.
      </p>
      <Button onClick={reset} className="mt-6">Try again</Button>
    </main>
  );
}
