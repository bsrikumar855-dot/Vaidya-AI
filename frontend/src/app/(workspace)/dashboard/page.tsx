import { CapabilityOverview } from "@/components/ui/capability-overview";
import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/dashboard");

export default function Page() {
  return (
    <DevelopmentPage path="/dashboard">
      <CapabilityOverview />
    </DevelopmentPage>
  );
}
