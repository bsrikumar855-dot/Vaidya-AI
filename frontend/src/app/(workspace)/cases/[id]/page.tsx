import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/cases/[id]");

export default function Page() {
  return <DevelopmentPage path="/cases/[id]" />;
}
