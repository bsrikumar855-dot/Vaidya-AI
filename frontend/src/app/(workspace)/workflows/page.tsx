import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/workflows");

export default function Page() {
  return <DevelopmentPage path="/workflows" />;
}
