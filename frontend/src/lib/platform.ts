import "server-only";
import { createApiClient } from "@vaidya/api-client";
import { connection } from "next/server";
import { cache } from "react";
import { loadPlatform } from "./platform-state";

const TIMEOUT_MS = 2000;

/** Asks the backend once per request; the result is shared by everything on the page. */
export const getPlatform = cache(async () => {
  await connection(); // request time only: status must never be baked into a build
  return loadPlatform(
    createApiClient({ baseUrl: process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000" }),
    AbortSignal.timeout(TIMEOUT_MS),
  );
});
