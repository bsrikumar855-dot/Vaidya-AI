import Link from "next/link";
import { cookies } from "next/headers";
import { CapabilityOverview } from "@/components/ui/capability-overview";
import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";
import { StatePanel } from "@/components/ui/state-panel";

export const metadata = routeMetadata("/dashboard");

async function getSessionStatus() {
  const session = (await cookies()).get("vaidya_session");
  if (!session) return "signed-out";
  const base = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000";
  try {
    const response = await fetch(`${base.replace(/\/+$/, "")}/api/v1/auth/session`, {
      headers: { cookie: `vaidya_session=${encodeURIComponent(session.value)}` },
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(5000),
    });
    if (response.status === 200) return "signed-in";
    if (response.status === 401) return "signed-out";
    return "unknown";
  } catch {
    return "unknown";
  }
}

export default async function Page() {
  const session = await getSessionStatus();
  return (
    <DevelopmentPage path="/dashboard">
      <div className="mt-8">
        <StatePanel
          state={session === "signed-in" ? "ready" : "unavailable"}
          title={session === "unknown" ? "Session status unavailable" : "Research workspaces"}
        >
          <Link
            href={session === "signed-out" ? "/login" : "/onboarding"}
            className="mt-2 inline-block text-link underline underline-offset-4"
          >
            {session === "signed-out" ? "Sign in to access workspaces" : "Manage workspaces"}
          </Link>
        </StatePanel>
      </div>
      <CapabilityOverview />
    </DevelopmentPage>
  );
}
