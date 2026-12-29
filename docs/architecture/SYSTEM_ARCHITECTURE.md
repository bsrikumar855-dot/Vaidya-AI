# System Architecture

Target architecture for Vaidya AI V1, plus what Phase 0 actually runs. Requirements are cited by ID from [requirements.yaml](../product/requirements.yaml); reasons are in the [ADRs](../decisions/README.md).

## Shape

A modular monolith ([ADR-0001](../decisions/ADR-0001-modular-monolith.md)) with two deployable Python roles built from one codebase (API and worker), a separate inference process ([ADR-0002](../decisions/ADR-0002-isolated-inference-workers.md)) and a Next.js frontend.

```mermaid
flowchart TB
  U[Browser] --> FE["Frontend: Next.js"]
  FE --> API["API: FastAPI /api/v1"]
  API --> PG[(PostgreSQL)]
  API --> OBJ[(S3-compatible storage)]
  API -->|enqueue job| RQ[(Redis)]
  API -. SSE job events .-> FE
  RQ --> W["Worker: Celery"]
  W -->|imports| INT["intelligence package: agents and engines"]
  INT -->|HTTP, internal network| MS["model-service"]
  INT --> QD[(Qdrant)]
  INT -->|policy-gated egress| EXT["LLM providers and literature APIs"]
  W --> PG
  W --> OBJ
  API --> IDP["OIDC provider: Keycloak"]
```

## Layers

| # | Layer | Code | Responsibility | Must not |
| --- | --- | --- | --- | --- |
| 01 | Presentation | `frontend/` | Workspaces, viewers, evidence and review UI | Decide safety, hold provider keys, call workers or storage directly |
| 02 | API and access control | `backend/app/api`, `core/security` | Validation, authentication, authorization, isolation, limits, versioning | Run inference or LLM calls in a request |
| 03 | Ingestion and privacy | E01, E02; backend upload service | Artifact validation, quarantine, privacy processing, suitability | Release an artifact before it is `ACCEPTED` |
| 04 | Intelligence orchestration | E13, E14, A01 | Planning, routing, budgets, checkpoints | Bypass layer 08 |
| 05 | Specialized intelligence | E03–E10; A02, A03, A04 | Documents, imaging, NLP, research, retrieval | Emit statements without provenance |
| 06 | Evidence and fusion | E11, E16, E17 | Entity linking, graph, timeline, cross-modal links | Discard conflicting sources |
| 07 | Reasoning and verification | E12, E15, E18, E19; A05, A06, A07 | Candidates, citation checks, entailment, contradiction | Let a generator verify itself |
| 08 | Safety and uncertainty | E20, E22 | Deterministic gate, abstention, review enforcement | Call an LLM to decide |
| 09 | Review and delivery | Backend review and report services, A08 | Review decisions, versions, exports | Edit an approved version in place |
| 10 | Shared infrastructure | `infrastructure/`, E21, E23, E24 cross-cut | Data stores, identity, telemetry, evaluation, deployment | Become a second source of truth |

Dependencies point downward through contracts only. `intelligence` never imports `app`; `app` imports `intelligence` only through its public protocol and registry. `model-service` imports neither. All three may import `vaidya_contracts`.

## Request-to-result path

```mermaid
sequenceDiagram
  actor User
  participant FE as Frontend
  participant API as FastAPI
  participant DB as PostgreSQL
  participant Q as Redis
  participant W as Celery worker
  participant I as intelligence
  participant M as model-service
  User->>FE: Start analysis
  FE->>API: POST AnalysisRequest with idempotency key
  API->>API: Authenticate, authorize, validate
  API->>DB: Insert job QUEUED and audit event
  API->>Q: Enqueue job id after commit
  API-->>FE: 202 JobStatus
  FE->>API: Subscribe to job events (SSE)
  Q->>W: Deliver job id
  W->>DB: Load job, set VALIDATING
  W->>I: Run workflow
  I->>M: Inference request
  M-->>I: ModelRun, or explicit MODEL_UNAVAILABLE
  I-->>W: EngineResult, VerificationResult, SafetyDecision
  W->>DB: Persist results and state AWAITING_REVIEW
  API-->>FE: state_changed events
  User->>FE: Review
  FE->>API: ReviewRecord
  API->>DB: Append review, set COMPLETED
```

Only identifiers travel through Redis. Clinical payloads stay in PostgreSQL and object storage.

## Trust boundaries

1. Browser to API: every request is authenticated and scoped to a workspace (SEC-01 to SEC-03).
2. API and worker to uploaded or retrieved text: untrusted data (SEC-04, SEC-12).
3. Worker to external providers: only permitted data classes, opt-in (SEC-07).
4. Worker to model-service: internal network, no egress, checksum-verified artifacts (SEC-11).

Threats and controls: [THREAT_MODEL.md](../security/THREAT_MODEL.md).

## Data ownership

| Store | Holds | If lost |
| --- | --- | --- |
| PostgreSQL | All authoritative records, job state, checkpoints, audit | Restore from backup |
| Object storage | Artifact bytes, explainability maps, report exports | Restore; hashes in PostgreSQL detect damage |
| Qdrant | Embeddings of evidence chunks | Rebuild from PostgreSQL |
| Redis | Queue, rate-limit counters, disposable cache | Re-enqueue non-terminal jobs from PostgreSQL |

## What runs in Phase 0

The frontend shell, the API health and capabilities endpoints, foundation migrations, the engine and agent registries, and an inference service that refuses to infer. There is no Celery worker, authentication, workflow, agent or medical model. Every intelligence component answers `NOT_IMPLEMENTED` or `UNAVAILABLE`. See [IMPLEMENTATION_STATUS.md](../development/IMPLEMENTATION_STATUS.md).

## Related

[Components](COMPONENT_DIAGRAMS.md) · [Workflows](WORKFLOWS.md) · [Integration](INTEGRATION_ARCHITECTURE.md) · [Deployment](DEPLOYMENT_ARCHITECTURE.md) · [Errors](ERROR_HANDLING.md) · [Dependencies](DEPENDENCY_MAP.md) · [Stack](TECH_STACK.md) · [Repository](REPOSITORY_STRUCTURE.md)
