import { existsSync, readdirSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { ROUTES } from "@/lib/routes";

const app = path.join(import.meta.dirname, "../src/app");
const pages = readdirSync(app, { recursive: true, encoding: "utf8" })
  .filter((f) => path.basename(f) === "page.tsx")
  .map((f) => "/" + path.dirname(f).split(path.sep).filter((s) => !/^(\(.*\)|\.)$/.test(s)).join("/"));

const EXPECTED = [
  "/", "/login", "/onboarding", "/dashboard", "/cases", "/cases/[id]", "/documents", "/imaging",
  "/claims", "/research", "/multimodal", "/timeline", "/evidence", "/workflows", "/reviews",
  "/reports", "/settings", "/admin",
];

describe("route registry", () => {
  it("contains exactly the 18 specified routes", () => {
    expect(ROUTES.map((r) => r.path).sort()).toEqual([...EXPECTED].sort());
  });

  it("matches the pages that exist on disk", () => {
    expect(existsSync(app)).toBe(true);
    expect(pages.sort()).toEqual([...EXPECTED].sort());
  });

  it("covers all twelve product modules", () => {
    const covered = new Set<string>(ROUTES.flatMap((r) => [...r.modules]));
    expect(covered.size).toBe(12);
  });
});
