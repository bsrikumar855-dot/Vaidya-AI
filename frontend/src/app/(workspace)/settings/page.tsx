import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/settings");

export default function Page() {
  return <DevelopmentPage path="/settings" />;
}
