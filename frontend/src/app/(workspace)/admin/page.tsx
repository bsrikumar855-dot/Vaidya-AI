import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/admin");

export default function Page() {
  return <DevelopmentPage path="/admin" />;
}
