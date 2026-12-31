import Link from "next/link";
import { routeMetadata } from "@/components/ui/development-page";
import { StatePanel } from "@/components/ui/state-panel";
import { CASE_LINK } from "@/features/cases/case-ui";
import { ImageSource } from "@/features/imaging/image-source";
import { correlationReference } from "@/lib/auth-proxy";

export const metadata = routeMetadata("/imaging");

export default async function Page({ searchParams }: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const query = await searchParams;
  const workspace = selectedId(query.workspace);
  const caseId = selectedId(query.case);
  const artifactId = selectedId(query.artifact);

  return (
    <div className="grid min-w-0 max-w-5xl gap-6">
      <h1 className="text-3xl font-semibold tracking-tight">Imaging studio</h1>
      {workspace && caseId && artifactId ? (
        <ImageSource key={`${workspace}/${caseId}/${artifactId}`} workspace={workspace} caseId={caseId} artifactId={artifactId} />
      ) : (
        <StatePanel state="empty" title="Choose an image from a case"
          description="Open the case’s Artifacts section and select an accepted PNG or JPEG.">
          <Link href="/cases" className={`mt-3 inline-block ${CASE_LINK}`}>Browse cases</Link>
        </StatePanel>
      )}
    </div>
  );
}

function selectedId(value: string | string[] | undefined): string | undefined {
  return typeof value === "string" ? correlationReference(value)?.toLowerCase() : undefined;
}
