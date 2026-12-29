import Link from "next/link";
import { routeMetadata } from "@/components/ui/development-page";
import { StatePanel } from "@/components/ui/state-panel";
import { correlationReference } from "@/lib/auth-proxy";

export const metadata = routeMetadata("/login");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { error, reference } = await searchParams;
  const failed = error === "sign-in" || error === "unavailable";
  const requestId = typeof reference === "string" ? correlationReference(reference) : null;
  return (
    <section className="mx-auto grid max-w-lg gap-6 py-10">
      <div className="grid gap-3">
        <h1 className="text-3xl font-semibold">Sign in</h1>
        <p className="max-w-prose text-muted">
          Use your organization’s identity provider to access your research workspaces.
        </p>
      </div>
      {failed && (
        <StatePanel
          state={error === "unavailable" ? "unavailable" : "error"}
          title={error === "unavailable" ? "Sign-in service unavailable" : "Sign-in could not be completed"}
          description="Try signing in again. If the problem continues, contact your workspace administrator."
        >
          {requestId && <p className="mt-2 break-all text-sm text-muted">Reference {requestId}</p>}
        </StatePanel>
      )}
      <p>
        {/* eslint-disable-next-line @next/next/no-html-link-for-pages -- OIDC requires a full browser navigation. */}
        <a
          href="/api/v1/auth/login"
          className="inline-flex min-h-10 items-center rounded-md border border-primary bg-primary px-4 py-2 font-medium text-on-primary hover:underline"
        >
          Continue to identity provider
        </a>
      </p>
      <Link href="/" className="w-fit text-link underline underline-offset-4">Return to home</Link>
    </section>
  );
}
