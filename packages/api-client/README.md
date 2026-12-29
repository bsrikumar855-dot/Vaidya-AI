# @vaidya/api-client

Typed client for the Vaidya AI backend. Owner: Codex (platform division).

The generated client covers routes registered by FastAPI. The original health helpers remain available for callers that use their existing readiness and error handling.

```ts
import { createPlatformClient } from "@vaidya/api-client";

const api = createPlatformClient({ baseUrl: "http://localhost:8000" });
const { data, error, response } = await api.GET("/api/v1/workspaces/{workspace_id}/cases/{case_id}", {
  params: { path: { workspace_id: workspaceId, case_id: caseId } },
});
```

Pass the platform origin as `baseUrl`; generated paths include `/api/v1`. Browser calls can use the same-origin gateway and its session cookie. Supply CSRF tokens for authenticated writes. Use `parseAs: "blob"` for downloads and supply a `FormData` body serializer for multipart uploads.

```ts
import { createApiClient } from "@vaidya/api-client";

const api = createApiClient({ baseUrl: "http://localhost:8000" });
const readiness = await api.ready({ signal: AbortSignal.timeout(3000) });
```

- `ready()` resolves for both 200 and 503, because "not ready" is a valid answer.
- Any other non-2xx status, or a body without the documented shape, throws `ApiRequestError` with `status` and the structured `body` (null when the response did not come from the API).
- Network failures and aborts reject with the original `fetch` error.

## Growing the client

After changing a route, update the [canonical API contract](../../docs/api/openapi.yaml) and run `python scripts/dev.py generate`. The generator snapshots the served OpenAPI and regenerates the client types. The code-generation workspace uses TypeScript 5 for the generator's peer dependency. The client and application continue to compile with TypeScript 6. CI checks for generated drift and uses oasdiff against the pull request base once it contains the snapshot.

```bash
npm test -w @vaidya/api-client
```
