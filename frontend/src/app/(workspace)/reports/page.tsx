import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/reports");

export default function Page() {
  return <DevelopmentPage path="/reports" />;
}
