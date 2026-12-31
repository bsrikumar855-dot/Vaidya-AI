import path from "node:path";
import type { NextConfig } from "next";

const repoRoot = path.join(import.meta.dirname, "..");

// Content-Security-Policy is set per request in src/proxy.ts because it carries a nonce.
const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "no-referrer" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
  { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
];

const config: NextConfig = {
  output: "standalone",
  outputFileTracingRoot: repoRoot,
  outputFileTracingIncludes: {
    "/pdf-resources/**": [
      "../node_modules/pdfjs-dist/package.json",
      "../node_modules/pdfjs-dist/cmaps/*",
      "../node_modules/pdfjs-dist/standard_fonts/*",
    ],
  },
  turbopack: { root: repoRoot },
  transpilePackages: ["@vaidya/api-client", "@vaidya/shared-contracts"],
  poweredByHeader: false,
  headers: async () => [{ source: "/:path*", headers: securityHeaders }],
};

export default config;
