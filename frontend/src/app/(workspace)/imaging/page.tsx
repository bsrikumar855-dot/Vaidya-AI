import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/imaging");

export default function Page() {
  return <DevelopmentPage path="/imaging" />;
}
