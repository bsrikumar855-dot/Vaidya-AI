import { Logo } from "@/components/ui/logo";
import { getPreferences } from "@/lib/preferences";
import { ThemeSwitch } from "./theme-switch";

export async function Header() {
  const { theme } = await getPreferences();
  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-line bg-surface px-4 py-3 md:px-6">
      <Logo />
      <ThemeSwitch initial={theme} />
    </header>
  );
}
