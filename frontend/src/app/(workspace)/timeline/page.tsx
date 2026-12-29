import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/timeline");

export default function Page() {
  return <DevelopmentPage path="/timeline" />;
}
