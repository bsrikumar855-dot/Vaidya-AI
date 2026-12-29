# Security Architecture and Controls

Scope: how each `SEC-*` requirement in [requirements.yaml](../product/requirements.yaml) is enforced. Risks are ranked in [THREAT_MODEL.md](THREAT_MODEL.md).

**Status: design.** Except where the table says otherwise, these controls are not implemented. The platform must not be exposed to a network or given real data until the V1 controls are verified.

## Control map

| Requirement | Enforcement point | Control | Phase 0 state |
| --- | --- | --- | --- |
| SEC-01 | API authentication dependency | Validate issuer, audience, signature, expiry and algorithm allowlist against provider JWKS. The browser holds a `Secure`, `HttpOnly`, `SameSite=Lax` session cookie, never a token in local storage | PLANNED: no endpoint accepts credentials |
| SEC-02 | API authorization dependency on every route | Permission check from the [matrix](AUTHORIZATION_MATRIX.md); a route without a declared permission fails a CI test | PLANNED |
| SEC-03 | Repository layer and PostgreSQL | Mandatory `workspace_id` filter plus row-level security keyed on a transaction-local setting; the application role is not the table owner and lacks `BYPASSRLS` | PARTIAL: tested policies on `workspace_members` and `audit_events`; Compose still logs in as the owner, which bypasses them (`BACKEND-003`) |
| SEC-04 | Artifact transport, object storage | Bounded multipart upload, file signatures, SHA-256, private quarantine, and a clean ClamAV verdict before download | PARTIAL. PDF storage and download verified end to end. Background reconciliation, production scanner deployment and E02 privacy processing remain |
| SEC-05 | Edge proxy and API middleware | Body limit before parsing; per-user and per-workspace limits in Redis; stricter limits on login and analysis submission | PLANNED |
| SEC-06 | Settings loader, CI | Environment or secret manager only; secret scan on every pull request | Settings and scan are Phase 0 deliverables, see [status](../development/IMPLEMENTATION_STATUS.md) |
| SEC-07 | Network policy, E14 routing | Workers use an egress allowlist; model service has no internet egress; E14 refuses a provider unless `allow_external_providers` and the data class permit it | PLANNED |
| SEC-08 | Ingress, database, storage | TLS 1.2+ outside a developer machine; encrypted volumes, buckets and backups | PLANNED: local Compose is plaintext |
| SEC-09 | Audit service | `AuditEvent` written in the same transaction as the change; application role has no `UPDATE` or `DELETE` on the table | PARTIAL: contract, append-only table and triggers exist; nothing writes events yet |
| SEC-10 | Retention job | [DATA_RETENTION.md](DATA_RETENTION.md) | PLANNED |
| SEC-11 | Model service loader | Hash the checkpoint before deserialization, reject on mismatch; prefer safetensors, never unpickle an unverified file | PLANNED: manifest contract requires a checksum for `AVAILABLE` |
| SEC-12 | E09, orchestration, A-agents | [PROMPT_INJECTION_DEFENSE.md](PROMPT_INJECTION_DEFENSE.md) | PLANNED |
| SEC-13 | CI | Dependency, image and secret scanning | See [status](../development/IMPLEMENTATION_STATUS.md) |

## Standing rules

1. Deny by default. A missing policy, role, scanner or verifier is a denial, not a pass.
2. Authorization happens before existence is revealed: another workspace's record returns `NOT_FOUND`, and the attempt is audited as `DENIED`.
3. Errors and logs carry identifiers and codes only. No clinical text, filenames, prompts, tokens or signed URLs.
4. Object storage is never public. Downloads stream through the API after an authorization check; no signed URLs are issued.
5. User-supplied URLs are never fetched. Literature connectors use a fixed host list, which removes the main SSRF path.
6. Parsers for PDF, DICOM and images run in a worker without credentials it does not need, with CPU, memory, page-count and time limits.
7. Development credentials are for localhost only. Configuration for `production` rejects development hosts; it cannot detect a weak password.

## Vulnerability handling targets (proposed)

| Severity | Fix or documented mitigation |
| --- | --- |
| Critical, exploitable | before any further merge |
| High | 7 days |
| Medium | 30 days |
| Low | next planned release |

A suppressed finding needs the advisory id, reason and expiry date in the suppression entry.
