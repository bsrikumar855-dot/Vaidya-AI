import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/reviews");

export default function Page() {
  return <DevelopmentPage path="/reviews" />;
}
