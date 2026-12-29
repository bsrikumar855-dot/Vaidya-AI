import Link from "next/link";

export default function NotFound() {
  return (
    <main id="main" className="px-4 py-16 md:px-10">
      <h1 className="text-3xl font-semibold tracking-tight">There is no page at this address</h1>
      <p className="mt-3 text-muted">Check the address, or go back to the workspace.</p>
      <Link href="/dashboard" className="mt-6 inline-block text-link underline underline-offset-4">
        Command center
      </Link>
    </main>
  );
}
