"use client";

export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <main id="main" className="px-4 py-16 md:px-10">
      <h1 className="text-3xl font-semibold tracking-tight">This page could not be shown</h1>
      <p className="mt-3 max-w-prose text-muted">
        Something failed while building the page. Try again; if it keeps failing, report the
        reference{error.digest ? ` ${error.digest}` : " and the time"}.
      </p>
      <button
        type="button"
        onClick={reset}
        className="mt-6 cursor-pointer rounded-md bg-primary px-5 py-2.5 font-medium text-on-primary"
      >
        Try again
      </button>
    </main>
  );
}
