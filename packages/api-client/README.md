# @vaidya/api-client

Typed client for the Vaidya AI backend. Owner: Codex (platform division).

**Status:** covers the three implemented operations only: liveness, readiness and capabilities. Planned endpoints are deliberately absent, so the frontend cannot call something that does not exist.

```ts
import { createApiClient } from "@vaidya/api-client";

const api = createApiClient({ baseUrl: "http://localhost:8000" });
const readiness = await api.ready({ signal: AbortSignal.timeout(3000) });
```

- `ready()` resolves for both 200 and 503, because "not ready" is a valid answer.
- Any other non-2xx status, or a body without the documented shape, throws `ApiRequestError` with `status` and the structured `body` (null when the response did not come from the API).
- Network failures and aborts reject with the original `fetch` error.

## Growing the client

The API contract is [docs/api/openapi.yaml](../../docs/api/openapi.yaml). Add a method when its operation becomes `IMPLEMENTED` there. Clinical types come from `@vaidya/shared-contracts`; do not redeclare them here. Once the first feature endpoints exist, replace the handwritten response types with types generated from the OpenAPI file and check them for drift in CI, as the shared contracts already do. That is tracked as platform backlog work.

```bash
npm test -w @vaidya/api-client
```
