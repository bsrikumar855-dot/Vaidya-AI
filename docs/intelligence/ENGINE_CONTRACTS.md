# Engine Contracts

Rules that apply to every engine. Engine-specific behaviour is in [ENGINE_REGISTRY.md](ENGINE_REGISTRY.md). Data shapes are defined only in [packages/shared-contracts](../../packages/shared-contracts); see [SHARED_CONTRACTS.md](../handoff/SHARED_CONTRACTS.md).

## Lifecycle

```mermaid
sequenceDiagram
  participant W as Worker
  participant R as run_engine
  participant E as Engine
  W->>R: EngineRequest
  R->>E: validate_input
  Note over R,E: InputValidationError or ContractError stops here
  R->>E: execute
  E-->>R: EngineResult
  R->>E: validate_output
  R->>E: check_readiness
  Note over R: Not ready but claims execution: RuntimeError
  R-->>W: EngineResult
```

| Step | Must | Must not |
| --- | --- | --- |
| `validate_input` | Check contract, engine id, operation and payload | Call models or services |
| `check_readiness` | List every unmet condition | Download, warm up or change state |
| `execute` | Return an `EngineResult` for every expected failure | Raise for expected failures, or substitute a model |
| `validate_output` | Validate against the canonical JSON Schema | Repair output |

An engine that is not ready returns `UNAVAILABLE` (built but unmet conditions) or `NOT_IMPLEMENTED` (no code) with mode `UNAVAILABLE`.

## Status meaning

| Status | Findings allowed | Errors |
| --- | --- | --- |
| `SUCCEEDED` | yes | empty |
| `PARTIAL` | yes | name what is missing |
| `ABSTAINED` | none that depend on the missing evidence | the reason |
| `FAILED` | discard | at least one |
| `UNAVAILABLE`, `NOT_IMPLEMENTED` | schema forbids them | at least one |

## Failures shared by all engines

| Condition | Code | Behaviour |
| --- | --- | --- |
| Request breaks its contract | `VALIDATION_FAILED` | Refuse, no retry |
| `timeout_ms` exceeded | `TIMEOUT` | Stop, retry only if the step is idempotent |
| `max_cost_usd` would be exceeded | `BUDGET_EXCEEDED` | Do not start the call (SAFE-10) |
| Output breaks its contract | `MODEL_OUTPUT_INVALID` | Discard (SAFE-11) |
| Job cancelled | `CANCELLED` | Stop at the next safe point |
| Unexpected exception | `INTERNAL_ERROR` | Log type and correlation id, not content |

Codes and HTTP mapping: [ERROR_CODES.md](../api/ERROR_CODES.md).

## Rules for implementers

1. Execution is idempotent for the same `EngineRequest.id`; a retry creates a new `run_id`.
2. `requires_review` is true whenever findings exist. The schema enforces it.
3. `confidence` is null unless E20 supplied a calibrated value or it is marked `calibrated: false` with a method.
4. `engine_version` changes with any change that can alter output.
5. Error messages and logs hold ids and codes, never clinical text.
6. `FIXTURE` results are for contract tests; storing one as a clinical result is a defect.
7. An engine reads other engines' output through contracts and never imports their internals.

## Adding an implementation

Implement the class, register it in `intelligence/contracts/engine.py`, cover each failure mode in the registry with a test, record an evaluation, then change the registry status. `WORKING` needs executed acceptance evidence.
