import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/documents");

export default function Page() {
  return <DevelopmentPage path="/documents" />;
}
