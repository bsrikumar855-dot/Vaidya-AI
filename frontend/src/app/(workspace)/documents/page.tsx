import Link from "next/link";
import { routeMetadata } from "@/components/ui/development-page";
import { StatePanel } from "@/components/ui/state-panel";
import { CASE_LINK } from "@/features/cases/case-ui";
import { DocumentSource } from "@/features/documents/document-source";
import { correlationReference } from "@/lib/auth-proxy";

export const metadata = routeMetadata("/documents");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const query = await searchParams;
  const workspace = documentId(query.workspace);
  const caseId = documentId(query.case);
  const artifactId = documentId(query.artifact);
  const page = typeof query.page === "string" && /^\d+$/.test(query.page) ? Number(query.page) : 1;
  const initialPage = Number.isSafeInteger(page) && page > 0 ? page : 1;

  return (
    <div className="grid min-w-0 max-w-5xl gap-6">
      <h1 className="text-3xl font-semibold tracking-tight">Document studio</h1>
      {workspace && caseId && artifactId ? (
        <DocumentSource key={`${workspace}/${caseId}/${artifactId}`} workspace={workspace} caseId={caseId}
          artifactId={artifactId} initialPage={initialPage} />
      ) : (
        <StatePanel state="empty" title="Choose a PDF from a case" description="Open the case’s Artifacts section and select an available PDF.">
          <Link href="/cases" className={`${CASE_LINK} mt-3 inline-block`}>Browse cases</Link>
        </StatePanel>
      )}
    </div>
  );
}

function documentId(value: string | string[] | undefined): string | undefined {
  return typeof value === "string" ? correlationReference(value)?.toLowerCase() : undefined;
}
