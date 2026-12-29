# Integration Architecture

How independently built parts connect. Contracts: [SHARED_CONTRACTS.md](../handoff/SHARED_CONTRACTS.md). API: [API_CONTRACTS.md](../api/API_CONTRACTS.md).

## Seams

| Seam | Producer → consumer | Contract | Transport |
| --- | --- | --- | --- |
| S1 | Frontend → API | `AnalysisRequest`, `JobStatus`, resources in `docs/api/openapi.yaml` | HTTPS JSON |
| S2 | API → frontend | `JobEvent` | SSE, resumed by `Last-Event-ID` = `seq` |
| S3 | API → worker | Job id only | Celery on Redis |
| S4 | Worker → intelligence | `EngineRequest` / `EngineResult`, `WorkflowState` | In-process Python call |
| S5 | Intelligence → model-service | `EngineRequest` subset in, `ModelRun` plus output out | Internal HTTP |
| S6 | Intelligence → providers | Adapters in `intelligence/providers` | HTTPS, policy-gated |
| S7 | Worker → PostgreSQL | Repository layer, owned by the platform division | SQL |

S4 is the boundary between the divisions. Codex implements the Celery task that calls it; Claude Code implements what is behind it. Neither may add fields outside the schema.

## Engine call (S4)

`validate_input` → `check_readiness` → `execute` → `validate_output`.

- Failed readiness returns an `EngineResult` with status `UNAVAILABLE` or `NOT_IMPLEMENTED`; it does not raise and never falls back to another model.
- Both sides call `vaidya_contracts.validate()` or `parse()`. Constructing a Pydantic model alone skips the cross-field safety rules.
- The intelligence package receives artifact bytes and evidence through injected ports, so it holds no database session and is testable without the platform.
- Checkpoints are `WorkflowState` objects handed to a platform-supplied store. They carry references, not clinical payloads.

## Delivery semantics

- **Submission** is idempotent per user, workspace, operation and key ([API_CONTRACTS.md](../api/API_CONTRACTS.md)). A repeat returns the existing job; the same key with a different body returns `CONFLICT`.
- **Enqueue** happens after commit. A periodic sweep re-enqueues `QUEUED` rows whose message was lost.
- **Delivery** is at least once. The worker takes a row lock and exits when the state has already moved on.
- **Results** are written in the same transaction as the state change and its `JobEvent`.
- **Cancellation** sets a flag that the orchestrator checks between steps; a running model call finishes or times out, and its output is discarded.

## External providers

An adapter call requires all of: provider configured, workspace policy allows it, artifact classification is not `UNCLASSIFIED`, `allow_external_providers` is true, budget remains. Any failure is an explicit error (FR-1302, SEC-07). The foundation starts without any provider key (NFR-07).

## Compatibility

Additive optional changes raise the minor version. Removing or renaming a field, narrowing an enum or adding a required field raises the major version and needs `schemas/v2`, a migration note and both owners' review (NFR-08). Adding an enum value is breaking for exhaustive consumers and is reviewed as such.
