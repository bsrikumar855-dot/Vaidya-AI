# Platform intelligence integration

This checkpoint covers the owner-approved foundation at `4130adc`. The runtime boundary is the in-process Python facade in [integration architecture](../architecture/INTEGRATION_ARCHITECTURE.md). The API operation and readiness state come from [OpenAPI](../api/openapi.yaml) and the runtime registries.

## Available platform interfaces

| Interface | Source and configuration | Scope |
| --- | --- | --- |
| `GET /api/v1/health/live`, `GET /api/v1/health/ready` | [Platform router](../../backend/app/api/v1/platform.py) | Process and dependency health |
| `GET /api/v1/capabilities` | [Capability service](../../backend/app/services/capabilities.py), with optional `MODEL_SERVICE_URL` for the internal model registry | Module, engine and agent registration statuses, and model manifests when the inference service responds |
| `intelligence.contracts.run_engine` | [Engine facade](../../intelligence/contracts/engine.py), v1.0.0 `EngineRequest` and `EngineResult` | Request validation, readiness refusal, output validation and request/result ownership checks. All registered adapters at the checkpoint return `NOT_IMPLEMENTED` |
| Model manifest catalog | Compose profile `inference`, internal `GET /v1/models` | Manifest metadata. The internal inference route explicitly returns `MODEL_UNAVAILABLE` for every registered model at the checkpoint |

Capabilities currently derive engine availability from registry implementation status. Before enabling submissions, the API must check operation and dependency readiness, and the worker must recheck readiness before starting. Worker repositories must verify case ownership and access for all nested evidence and artifact references before persisting results. [Engine registry](../intelligence/ENGINE_REGISTRY.md) · [Model registry](../intelligence/MODEL_REGISTRY.md)

## Planned integration

Every row uses contract v1.0.0 at the checkpoint. The API entries below are operation IDs from OpenAPI. Engine and agent selections list primary dependencies. The complete route dependencies live in the [route registry](../../frontend/src/lib/routes.ts).

| Capability | Primary engine or agent | API operation | Frontend | Readiness and configuration |
| --- | --- | --- | --- | --- |
| Document analysis and entities | E01–E05, A02 | `analyzeDocuments`, `listEntities` | `/documents` | Unavailable. Needs the worker adapter, approved artifact access, and document engines with source coordinates. |
| Imaging analysis | E06, E21, A03 | `analyzeImages` | `/imaging` | Unavailable. Needs isolated inference, a validated model for the requested modality, and source-linked explanation artifacts. |
| Claim verification | E12, E19, A06, A07 | `verifyClaim`, `getVerification` | `/claims` | Unavailable. Needs eligible sources, exact evidence references, and an independent verifier. |
| Medical research | E07–E10, E12, A04 | `startResearch`, `getEvidenceSource`, `getEvidenceChunk` | `/research` | Unavailable. Needs approved sources, retrieval, licensing metadata, and citation validation. |
| Multimodal analysis | E15, E16, E18, E20, A05 | `analyzeMultimodal` | `/multimodal` | Unavailable. Needs validated upstream observations and cross-modal lineage. |
| Longitudinal analysis | E05, E17 | `analyzeTimeline`, `getTimeline` | `/timeline` | Unavailable. Needs case observations with source timestamps and comparable measurement units. |
| Evidence graph | E11, E12, E18 | `buildEvidenceGraph`, `getEvidenceGraph` | `/evidence` | Unavailable. Needs persisted verified evidence and case-scoped graph references. |
| Job progress and trace | E13, E14, E24, A01 | `getJob`, `streamJobEvents`, `cancelJob`, `getExecutionTrace` | `/workflows` | Unavailable. Needs PostgreSQL checkpoints and events, Redis queue, worker cancellation, and safe trace storage. |
| Safety and review | E20, E22 | `listSafetyDecisions`, `listReviews`, `createReview` | `/reviews` | Unavailable. Needs deterministic decisions, durable audit, and explicit reviewer authorization. |
| Report generation and export | E12, E22, A08 | `generateReport`, `getReport`, `downloadReport` | `/reports` | Unavailable. Needs persisted review decisions, a report renderer, and authorized artifact download. |

## Evidence and next checkpoint

- The [foundation completion report](FOUNDATION_COMPLETION_REPORT.md) records passing contract and unavailable-path tests. Those runs do not verify live medical execution.
- [Foundation intelligence tests](../../intelligence/tests/test_intelligence_foundation.py) check that all registered engine operations return `NOT_IMPLEMENTED`, agents return `UNAVAILABLE`, and foreign result envelopes are rejected. [Backend platform tests](../../backend/tests/test_platform_api.py) cover capability responses. [Internal model-service tests](../../model-service/tests/test_model_service.py) exercise the manifest catalog and refusal.
- Review [ADR-0021](../decisions/ADR-0021-durable-execution-records.md) before the execution schema migration (`BACKEND-009`). `INTEGRATION-002` depends on the durable jobs and schema plus the intelligence trace producer. No workflow adapter or live analysis evidence exists at this checkpoint.
- At the next checkpoint, validate the facade schemas, exercise real readiness and negative-path behavior, and record an authorized workflow with its persisted results, review state and trace before changing any route availability.
