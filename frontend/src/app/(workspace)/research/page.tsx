import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/research");

export default function Page() {
  return <DevelopmentPage path="/research" />;
}
