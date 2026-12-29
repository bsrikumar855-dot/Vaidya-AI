import type { ReactNode } from "react";
import { Header } from "@/components/shell/header";

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <Header />
      <main id="main" tabIndex={-1} className="px-4 py-10 outline-none md:px-10">
        {children}
      </main>
    </>
  );
}
