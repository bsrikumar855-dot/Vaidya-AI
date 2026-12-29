import createClient, { type ClientOptions } from "openapi-fetch";
import type { paths } from "./schema";

export type { paths as PlatformPaths } from "./schema";

export function createPlatformClient(options: ClientOptions = {}) {
  return createClient<paths>({ credentials: "same-origin", cache: "no-store", ...options });
}
