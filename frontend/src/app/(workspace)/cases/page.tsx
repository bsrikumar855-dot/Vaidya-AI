import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/cases");

export default function Page() {
  return <DevelopmentPage path="/cases" />;
}
