# Error Handling

Engines, jobs and runs use `EngineError` ([schema](../../packages/shared-contracts/schemas/v1/engine-error.schema.json)). HTTP responses use `ApiError`, which shares its codes. Codes and HTTP mapping: [ERROR_CODES.md](../api/ERROR_CODES.md).

## Principles

1. An error is data. Engines return it inside `EngineResult`; they do not raise across seam S4.
2. No silent fallback: a failed model, provider or verifier is never replaced without a recorded, policy-approved routing decision (FR-1302, SAFE-01).
3. `ABSTAINED` is a correct outcome, not an error. It carries limitations and a `SafetyDecision`.
4. Messages name components and identifiers, never clinical content, secrets or stack traces (NFR-05, SEC-06).
5. Partial results are allowed only as status `PARTIAL` with the missing parts listed.

## Where errors are converted

| Layer | Raises or receives | Emits |
| --- | --- | --- |
| Router | Validation or domain exception | HTTP status plus error body with correlation id |
| Worker | Engine errors, timeouts, crashes | Job state `FAILED` with errors, `JobEvent`, audit event |
| Orchestrator | Step errors | Retry, skip an optional step, abstain or fail |
| Engine | Exceptions inside `execute` | `EngineResult` status `FAILED` |
| Model service | Missing weights, bad input or output | HTTP error with the same codes |
| Frontend | Error body | Named state: error, unavailable, unauthorized or offline; never an empty success |

## Retry policy

| Class | Examples | Action |
| --- | --- | --- |
| Transient | `TIMEOUT`, `PROVIDER_ERROR`, `DEPENDENCY_UNAVAILABLE`, `RATE_LIMITED` | Exponential backoff with jitter, at most 3 attempts, within the job budget |
| Deterministic | `VALIDATION_FAILED`, `UNSUPPORTED_MODALITY`, `MODEL_CHECKSUM_MISMATCH`, `CITATION_INVALID` | Never retry |
| Model output | `MODEL_OUTPUT_INVALID` | One retry for LLM structured output; none for imaging models |
| Limits | `BUDGET_EXCEEDED`, `SAFETY_BLOCKED` | Stop; never retry automatically |

`EngineError.retryable` states the producer's view; the orchestrator still applies the budget.

## Failure decisions

```mermaid
flowchart TD
  F["Step error"] --> R{"Retryable and budget left?"}
  R -- yes --> A["Retry with backoff"]
  R -- no --> O{"Step required?"}
  O -- no --> S["Mark step, add limitation, continue"]
  O -- yes --> Q{"Lack of evidence or verifier?"}
  Q -- yes --> AB["ABSTAINED or verification withheld"]
  Q -- no --> X["FAILED"]
```

## Crash recovery

A worker that stops mid-job leaves a non-terminal row with an old heartbeat. A sweep resumes it from the last checkpoint up to the retry limit, then marks it `FAILED` (NFR-04). Completed steps are not executed again: each step records its `run_id` before the checkpoint advances.

These behaviours are design requirements. Phase 0 implements only the API error envelope, correlation ids and the explicit unavailable results.
