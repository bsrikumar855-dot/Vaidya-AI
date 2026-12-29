import type { ReactNode } from "react";
import { Header } from "@/components/shell/header";
import { Nav } from "@/components/shell/nav";
import { getPreferences } from "@/lib/preferences";

export default async function WorkspaceLayout({ children }: { children: ReactNode }) {
  const { navCollapsed } = await getPreferences();
  return (
    <>
      <Header />
      <div className="flex flex-1 flex-col md:flex-row">
        <Nav initiallyCollapsed={navCollapsed} />
        <main id="main" tabIndex={-1} className="min-w-0 flex-1 px-4 py-8 outline-none md:px-10">
          {children}
        </main>
      </div>
    </>
  );
}
