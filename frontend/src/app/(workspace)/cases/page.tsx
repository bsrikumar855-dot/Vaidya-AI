import { routeMetadata } from "@/components/ui/development-page";
import { CaseDirectory } from "@/features/cases/case-directory";

export const metadata = routeMetadata("/cases");

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ workspace?: string }>;
}) {
  const { workspace } = await searchParams;
  return (
    <div className="grid max-w-5xl gap-6">
      <h1 className="text-3xl font-semibold tracking-tight">Cases</h1>
      <CaseDirectory key={workspace} preferredWorkspace={workspace} />
    </div>
  );
}
