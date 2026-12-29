# Error Codes

Owner: Codex (platform). The code list is canonical in [common.schema.json](../../packages/shared-contracts/schemas/v1/common.schema.json) (`ErrorCode`); this page defines meaning. A test fails if the two differ.

The same code can appear in two places: as an HTTP error (`ApiError`, below), or inside a job, engine or agent result (`EngineError`) after the API already answered 202. "HTTP" is the status when the problem is known during the request; "—" means the code only appears in results.

```json
{"error": {"code": "NOT_FOUND", "message": "Resource not found.", "correlation_id": "0b8f6a0e-6b1f-4a39-9d0c-0d2f0a4c1c11", "details": {}}}
```

Messages and details never contain clinical content, secrets, stack traces or internal hostnames.

| Code | HTTP | Retryable | Safety rule | Meaning |
| --- | --- | --- | --- | --- |
| `VALIDATION_FAILED` | 422 (400 malformed, 412 stale `If-Match`, 428 missing `If-Match`) | No | | Request or payload violates its contract. `details` name fields, not values. |
| `UNAUTHENTICATED` | 401 | After sign-in | SAFE-09 | No valid session. |
| `FORBIDDEN` | 403 | No | SAFE-09 | Member of the workspace, but role or case policy denies the action. |
| `NOT_FOUND` | 404 (405 unknown method) | No | SAFE-09 | Does not exist, or belongs to a workspace the caller cannot see. |
| `CONFLICT` | 409 | After re-reading | | State conflict, for example a stale subject version or a reused idempotency key. |
| `RATE_LIMITED` | 429 | Yes, after `Retry-After` | | Request rate exceeded. |
| `PAYLOAD_TOO_LARGE` | 413 | No | | Body or file exceeds the limit. |
| `UNSUPPORTED_MEDIA_TYPE` | 415 | No | | Detected file type is not accepted. |
| `UNSUPPORTED_MODALITY` | 422 | No | SAFE-02 | No engine supports this modality; the input is rejected. |
| `MALWARE_DETECTED` | — | No | | Artifact scan failed; the artifact becomes `REJECTED`. |
| `OCR_UNREADABLE` | — | No | SAFE-03 | A region could not be read. The value stays null. |
| `NOT_IMPLEMENTED` | 501 | No | | The component is registered but has no implementation. |
| `ENGINE_UNAVAILABLE` | 503 | Yes | | The engine exists but its readiness check fails. |
| `MODEL_UNAVAILABLE` | 503 | No | SAFE-01 | No verified checkpoint. There is never a substitute prediction. |
| `MODEL_CHECKSUM_MISMATCH` | 503 | No | SAFE-01 | Model file does not match its manifest and was not loaded. |
| `MODEL_OUTPUT_INVALID` | — | No | SAFE-11 | Output failed contract validation and was discarded. |
| `EVIDENCE_NOT_FOUND` | — | No | SAFE-04 | Retrieval returned nothing usable; the job ends `ABSTAINED`. |
| `CITATION_INVALID` | — | No | SAFE-05 | Citation is missing or its quote is not verbatim in the source; the claim is rejected. |
| `VERIFIER_UNAVAILABLE` | — | Yes | SAFE-07 | Independent verification could not run; verified status is withheld. |
| `SAFETY_BLOCKED` | — | No | | The safety gate returned `BLOCK`; see `triggered_rules`. |
| `BUDGET_EXCEEDED` | — | No | SAFE-10 | Cost, time or step budget exhausted; execution stopped. |
| `TIMEOUT` | 504 | Yes | | A step exceeded its time limit. |
| `CANCELLED` | — | No | | Stopped at the user's request. |
| `PROVIDER_ERROR` | 502 | Yes | | An external provider failed. The provider is not swapped silently. |
| `DEPENDENCY_UNAVAILABLE` | 503 | Yes | | Database, queue, index or storage unreachable. |
| `INVALID_STATE_TRANSITION` | 409 | No | | Requested job transition is not in the [state machine](../../packages/shared-contracts/state-machines/job-state.json). |
| `INTERNAL_ERROR` | 500 | Yes, once | | Unexpected failure. Details are only in the logs, found by correlation id. |

"Retryable" describes the default. In an `EngineError` the `retryable` field is authoritative for that occurrence. Where retries happen and how often: [ERROR_HANDLING.md](../architecture/ERROR_HANDLING.md).

An abstention is not an error: `ABSTAINED` is a successful refusal to conclude, and carries the reason as an error entry.
