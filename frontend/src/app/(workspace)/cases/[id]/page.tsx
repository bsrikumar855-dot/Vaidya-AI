import Link from "next/link";
import { routeMetadata } from "@/components/ui/development-page";
import { CaseDetail } from "@/features/cases/case-detail";
import { CASE_LINK } from "@/features/cases/case-ui";
import { correlationReference } from "@/lib/auth-proxy";

export const metadata = routeMetadata("/cases/[id]");

export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ workspace?: string }>;
}) {
  const [{ id }, { workspace }] = await Promise.all([params, searchParams]);
  const scope = correlationReference(typeof workspace === "string" ? workspace : null);
  return (
    <div className="grid max-w-5xl gap-6">
      <h1 className="text-3xl font-semibold tracking-tight">Case</h1>
      {scope && correlationReference(id) ? <CaseDetail key={`${scope}/${id}`} workspace={scope} id={id} />
        : <Link href="/cases" className={CASE_LINK}>Choose a case from the workspace list</Link>}
    </div>
  );
}
