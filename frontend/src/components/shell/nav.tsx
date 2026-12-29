"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { setPreference } from "@/lib/client-preferences";
import { NAV_GROUPS, ROUTES } from "@/lib/routes";

/** Desktop: a column that can be hidden. Small screens: a disclosure that starts closed. */
export function Nav({ initiallyCollapsed }: { initiallyCollapsed: boolean }) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(initiallyCollapsed);
  const [open, setOpen] = useState(false);

  function toggleDesktop() {
    setCollapsed(!collapsed);
    setPreference("vaidya-nav", collapsed ? null : "collapsed");
  }

  const button =
    "m-3 cursor-pointer rounded-md border border-control bg-surface px-3 py-1.5 text-sm hover:bg-raised";

  return (
    <div
      className={`border-line max-md:border-b md:shrink-0 md:border-r ${collapsed ? "" : "md:w-60"}`}
    >
      <button
        type="button"
        className={`${button} md:hidden`}
        aria-expanded={open}
        aria-controls="primary-nav"
        onClick={() => setOpen(!open)}
      >
        {open ? "Close menu" : "Open menu"}
      </button>
      <button
        type="button"
        className={`${button} max-md:hidden`}
        aria-expanded={!collapsed}
        aria-controls="primary-nav"
        onClick={toggleDesktop}
      >
        {collapsed ? "Show menu" : "Hide menu"}
      </button>
      <nav
        id="primary-nav"
        aria-label="Primary"
        className={`px-3 pb-6 ${open ? "" : "max-md:hidden"} ${collapsed ? "md:hidden" : ""}`}
        onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
      >
        {NAV_GROUPS.map((group) => (
          <section key={group} aria-labelledby={`nav-${group}`} className="mt-4 first:mt-1">
            <h2 id={`nav-${group}`} className="px-3 pb-1 text-sm text-muted">
              {group}
            </h2>
            <ul>
              {ROUTES.filter((r) => r.nav === group).map((route) => {
                const current = pathname === route.path || pathname.startsWith(`${route.path}/`);
                return (
                  <li key={route.path}>
                    <Link
                      href={route.path}
                      aria-current={current ? "page" : undefined}
                      onClick={() => setOpen(false)}
                      className={`block rounded-md px-3 py-1.5 hover:bg-raised ${current ? "bg-raised font-semibold text-ink shadow-[inset_3px_0_0_var(--v-primary)]" : "text-ink"}`}
                    >
                      {route.title}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </section>
        ))}
      </nav>
    </div>
  );
}
