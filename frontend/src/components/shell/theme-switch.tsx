"use client";

import { useState } from "react";
import { applyTheme } from "@/lib/client-preferences";

const OPTIONS = [
  { value: null, label: "System" },
  { value: "light", label: "Light" },
  { value: "dark", label: "Dark" },
] as const;

type Choice = (typeof OPTIONS)[number]["value"];

export function ThemeSwitch({ initial }: { initial: Choice }) {
  const [theme, setTheme] = useState<Choice>(initial);

  function choose(value: Choice) {
    setTheme(value);
    applyTheme(value);
  }

  return (
    <fieldset className="flex rounded-md border border-control bg-surface p-0.5 text-sm">
      <legend className="sr-only">Colour theme</legend>
      {OPTIONS.map(({ value, label }) => (
        <label
          key={label}
          className="cursor-pointer rounded px-2.5 py-1 text-muted has-checked:bg-raised has-checked:font-medium has-checked:text-ink has-focus-visible:outline-2 has-focus-visible:outline-link"
        >
          <input
            type="radio"
            name="theme"
            className="sr-only"
            checked={theme === value}
            onChange={() => choose(value)}
          />
          {label}
        </label>
      ))}
    </fieldset>
  );
}
