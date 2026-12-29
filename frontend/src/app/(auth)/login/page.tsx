import Link from "next/link";
import { DevelopmentPage, routeMetadata } from "@/components/ui/development-page";

export const metadata = routeMetadata("/login");

export default function Page() {
  return (
    <DevelopmentPage path="/login">
      <p className="mt-6 max-w-prose">
        Accounts do not exist yet, so there is nothing to sign in to and no password field here. You
        can look around the{" "}
        <Link href="/dashboard" className="text-link underline underline-offset-4">
          workspace shell
        </Link>{" "}
        without an account; it holds no data.
      </p>
    </DevelopmentPage>
  );
}
