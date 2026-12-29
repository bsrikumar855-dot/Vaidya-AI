import { cookies } from "next/headers";

export type Theme = "light" | "dark";

/** Read on the server so the first paint is already right: no flash, no inline script. */
export async function getPreferences(): Promise<{ theme: Theme | null; navCollapsed: boolean }> {
  const jar = await cookies();
  const theme = jar.get("vaidya-theme")?.value;
  return {
    theme: theme === "light" || theme === "dark" ? theme : null,
    navCollapsed: jar.get("vaidya-nav")?.value === "collapsed",
  };
}
