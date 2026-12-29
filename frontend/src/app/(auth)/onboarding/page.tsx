import { routeMetadata } from "@/components/ui/development-page";
import { WorkspaceSetup } from "./workspace-setup";

export const metadata = routeMetadata("/onboarding");

export default function Page() {
  return (
    <section className="mx-auto grid max-w-2xl gap-6 py-10">
      <h1 className="text-3xl font-semibold">Set up a workspace</h1>
      <WorkspaceSetup />
    </section>
  );
}
