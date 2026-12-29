import { routeMetadata } from "@/components/ui/development-page";
import { MemberAdmin } from "@/features/access/member-admin";

export const metadata = routeMetadata("/admin");

export default function Page() {
  return <div className="grid gap-6">
    <h1 className="text-3xl font-semibold">Administration</h1>
    <MemberAdmin />
  </div>;
}
