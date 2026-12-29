import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/onboarding");

export default function Page() {
  return <DevelopmentPage path="/onboarding" />;
}
