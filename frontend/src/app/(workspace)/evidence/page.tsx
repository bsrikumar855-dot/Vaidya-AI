import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/evidence");

export default function Page() {
  return <DevelopmentPage path="/evidence" />;
}
