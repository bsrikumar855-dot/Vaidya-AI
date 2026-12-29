import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const css = readFileSync(new URL("../tokens.css", import.meta.url), "utf8");
const tokens = Object.fromEntries(
  [...css.matchAll(/--v-([\w-]+): light-dark\((#\w{6}), (#\w{6})\)/g)].map((m) => [
    m[1]!,
    { light: m[2]!, dark: m[3]! },
  ]),
);

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number];
  return (hi + 0.05) / (lo + 0.05);
}

const TEXT = ["ink", "muted", "link", "accent", "success", "warning", "error"];
const BACKGROUNDS = ["canvas", "surface", "raised"];

describe.each(["light", "dark"] as const)("%s theme", (theme) => {
  const pairs = TEXT.flatMap((fg) => BACKGROUNDS.map((bg) => [fg, bg] as const));

  it.each([...pairs, ["on-primary", "primary"] as const])("%s on %s meets 4.5:1", (fg, bg) => {
    expect(contrast(tokens[fg]![theme], tokens[bg]![theme])).toBeGreaterThanOrEqual(4.5);
  });

  it.each(["canvas", "surface"])("control outline on %s meets 3:1", (bg) => {
    expect(contrast(tokens.control![theme], tokens[bg]![theme])).toBeGreaterThanOrEqual(3);
  });
});
