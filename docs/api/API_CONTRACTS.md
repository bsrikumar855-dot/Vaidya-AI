# API Contracts

Owner: Codex (platform). The operation list lives only in [openapi.yaml](openapi.yaml); this page defines the rules that apply to all operations. Errors: [ERROR_CODES.md](ERROR_CODES.md). Streaming: [EVENT_CONTRACTS.md](EVENT_CONTRACTS.md).

## What exists today

`x-implementation-status: IMPLEMENTED` marks registered endpoints. The Phase 1 checkpoint includes health and capabilities, OIDC and sessions, workspace management and invitations, core case management and access lists, and the workspace audit query. Unregistered paths return 404 `NOT_FOUND`. A contract test compares these markers with actual routes.

The rules below apply to implemented operations. Asynchronous jobs and clinical review remain planned.

## Versioning

- The major version is in the path (`/api/v1`). Adding an optional request field, a response field or an endpoint is compatible. Removing, renaming, tightening or adding an enum value a client must handle is breaking.
- Breaking changes need an ADR and a new major version; both versions run until known clients have moved.
- Payload contracts carry their own `schema_version`; see [SHARED_CONTRACTS.md](../handoff/SHARED_CONTRACTS.md).

## Correlation

Send `X-Correlation-ID` with a UUID to join client and server logs. A missing or malformed value is replaced, not rejected. The effective id is returned as a header on every response and inside every error, and is copied to jobs, runs and audit events.

## Authentication

Browser sessions, through an OIDC provider (FR-0101, SEC-01): `/auth/login` starts Authorization Code flow with PKCE, `/auth/callback` validates the tokens server-side and sets an opaque `HttpOnly`, `Secure`, `SameSite=Lax` cookie. Tokens never reach browser JavaScript. `DELETE /auth/session` revokes the session immediately.

State-changing requests must also send `X-CSRF-Token` with the value from `GET /auth/session`. Health and capability endpoints are public and expose no tenant data.

## Authorization and tenancy

The workspace is always in the path. The caller's roles come from the database, never from the request. Each operation lists permitted roles in `x-roles`; the full policy is in the [authorization matrix](../security/AUTHORIZATION_MATRIX.md).

| Situation | Response |
| --- | --- |
| No valid session | 401 |
| Not a member of the workspace | 404 |
| Resource belongs to another workspace, or to a case the caller cannot see | 404 |
| Can see the resource, but the role forbids the action | 403 |

404 is used wherever 403 would reveal that something exists. Every denial is audited (SAFE-09), whichever status is returned.

### Membership and invitations

Owners and administrators manage membership through the workspace members endpoints. Only an owner may grant ownership or modify an owner. Removing or demoting the last active owner returns 409. Readers with the clinician reviewer or researcher role see active members. Pending invitations appear only to owners and administrators.

Invitation creation returns a member-shaped response with status `INVITED`. In that state `user_id` is the invitation handle for editing roles or revoking the invitation. The user ID identifies the actual user once the membership is active. Invitations are accepted in onboarding after signing in with the matching verified email and OIDC issuer. Email domain matching is case-insensitive. The local part is matched exactly. Pending invitations expire after seven days. Delivery is in-app.

### Restricted cases

The case access endpoints use the case ETag. A restricted case is visible to named active workspace members with the required role permission. Owners and administrators can override the access list, with an audit event on access. Researchers can manage access to their own visible cases and must retain their access when restricting them. Removal from a workspace also removes its case grants. The 404 behavior applies to reads, edits, archive attempts and retried case creations.

`POST /workspaces/{workspace_id}/cases/{case_id}/restore` reopens an archived case. It requires a valid session, CSRF token, current case ETag and the same case management permission as archive. Restoration preserves the access list, returns the new ETag, and writes a `case.restored` audit event. Active cases return 409 and cases pending erasure remain inaccessible.

`GET /workspaces/{workspace_id}/cases` accepts optional `q` and `status`. Search trims surrounding whitespace and matches a case-insensitive literal substring of the title or subject pseudonym. A status of `OPEN`, `CLOSED` or `ARCHIVED` takes precedence over `include_archived`. Results are filtered before pagination and ordered by newest creation first. Continue with the same filters for each cursor. Case visibility and erasure filtering apply on every page.

## Asynchronous work

1. `POST …/analyses/{type}` or `POST …/reports` validates input, authorization and capability availability.
2. If the engine or model is unavailable, the answer is 503 with `ENGINE_UNAVAILABLE` or `MODEL_UNAVAILABLE`, or 501 `NOT_IMPLEMENTED`, and no job is created.
3. Otherwise the job is stored and queued and the answer is 202 with a `JobStatus` and a `Location` header.
4. The client streams events or polls. Results are read from the case resources listed in `result_ids`.

`COMPLETED` means execution and review finished. Clinical approval is only `review_status: APPROVED` (SAFE-12). `ABSTAINED` is a normal outcome and must be displayed with its reason.

Cancellation is cooperative: 202 means the request was recorded, and the job becomes `CANCELLED` at the next checkpoint.

## Idempotency

Creating operations require an `Idempotency-Key` header of 8–128 characters, scoped to user, workspace and operation, and kept for 24 hours.

- Same key and same body: the original response is returned.
- Same key and different body: 409 `CONFLICT`.
- Same key while the first request is still running: 409 `CONFLICT` with `Retry-After`.

The key is stored as `AnalysisRequest.idempotency_key` for jobs, so a retried submission cannot start a second analysis.

## Pagination

Lists take `limit` (1–100, default 25) and `cursor`, and return `items` and `next_cursor`. Cursors are opaque, signed, and bound to the workspace and filter; a foreign or altered cursor gives 422. Order is `created_at` descending with `id` as tie-breaker, unless the operation says otherwise. Totals are not returned.

## Concurrency

Mutable resources return their version as `ETag`. Updates must send it as `If-Match`: missing gives 428, stale gives 412. Reviews carry `subject_version` instead and fail with 409 when the subject has changed, so nobody approves content they have not seen.

Reports, reviews and audit events are immutable. A correction creates a new version.

## Files

Uploads accept one multipart file. The current allowlist is PDF up to 50 MiB and PNG or JPEG up to 200 MiB. The API checks file signatures, matching artifact fields and size, sanitizes the filename, and stores a SHA-256 digest. The uploaded MIME header is unused.

The upload stays in private quarantine until a clean ClamAV result and an eligible declaration permit acceptance. Unclassified files and scanner outages leave the artifact pending. A malware rejection is terminal. Repeating the same upload with its original idempotency key can retry a pending scan within 24 hours. The content endpoint returns 409 for pending or rejected items.

The list, metadata, upload and download operations enforce current parent-case access. Downloads stream as `application/octet-stream` with a sanitized `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff` and `Cache-Control: private, no-store`. Responses include an opaque artifact storage reference. The backend resolves it to the private bucket.

## Limits

Rate limits apply per user, and per IP address before sign-in, with 429 and `Retry-After`. Values are configuration and will be set from load tests; none has been measured yet.
