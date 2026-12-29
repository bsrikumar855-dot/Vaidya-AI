import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/claims");

export default function Page() {
  return <DevelopmentPage path="/claims" />;
}
