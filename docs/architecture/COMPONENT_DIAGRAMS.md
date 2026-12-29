# Component Diagrams

Target V1 components. All intelligence components are specifications today. Engine and agent definitions: [ENGINE_REGISTRY.md](../intelligence/ENGINE_REGISTRY.md), [AGENT_REGISTRY.md](../intelligence/AGENT_REGISTRY.md).

## Backend

```mermaid
flowchart LR
  R["api/v1 routers"] --> S[services]
  S --> D["domain rules"]
  S --> RP[repositories]
  RP --> DB["database: SQLAlchemy models"]
  S --> EV["core/events: outbox and SSE"]
  R --> SEC["core/security: authn, authz"]
  R --> POL["core/policies: limits"]
  S --> WK["workers: Celery tasks"]
  WK --> INT["intelligence public protocol"]
  C["vaidya_contracts"] --> R
  C --> WK
```

Routers do no business logic; repositories require a workspace id argument on every query (SEC-03).

## Intelligence

```mermaid
flowchart TB
  A01["A01 Supervisor"] --> E13["E13 Orchestration"]
  E13 --> E14["E14 Model routing"]
  subgraph Specialized
    A02["A02 Document"] --> DOC["E03, E04, E05"]
    A03["A03 Imaging"] --> IMG["E06"]
    A04["A04 Research"] --> RES["E07, E09, E10"]
  end
  E13 --> A02
  E13 --> A03
  E13 --> A04
  Specialized --> FUS["E16 Fusion, E17 Longitudinal, E11 Graph"]
  FUS --> A05["A05 Reasoning: E15"]
  A05 --> A06["A06 Verification: E12, E19"]
  A06 --> A07["A07 Contradiction: E18"]
  A07 --> E22["E22 Safety gate, with E20"]
  E22 --> HR["Human review"]
  HR --> A08["A08 Report"]
  E08["E08 Knowledge ingestion"] --> RES
```

E01 and E02 run before E13. E21 attaches explainability to E06 and E15 outputs. E23 runs offline. E24 observes everything.

## Safety gate placement

```mermaid
flowchart LR
  CF["Candidate findings"] --> V{"Verifier available and independent?"}
  V -- no --> WH["Verified status withheld, SAFE-07"]
  V -- yes --> CI{"Citations valid?"}
  CI -- no --> RJ["Claim rejected, SAFE-05"]
  CI -- yes --> G["E22 deterministic rules"]
  WH --> G
  G -- ALLOW_FOR_REVIEW --> HR["AWAITING_REVIEW"]
  G -- ABSTAIN --> AB["ABSTAINED"]
  G -- BLOCK --> FL["FAILED with SAFETY_BLOCKED"]
```

The drawing shows a job with one subject. For several, see the [job outcome table](../security/MEDICAL_SAFETY_POLICY.md#job-outcome).

There is no path from a model output to a reader-facing approved finding that skips the gate and a human (SAFE-12).

## Model service

```mermaid
flowchart LR
  REQ["Inference request"] --> MF["Manifest lookup"]
  MF --> AV{"AVAILABLE and checksum matches?"}
  AV -- no --> ER["MODEL_UNAVAILABLE or MODEL_CHECKSUM_MISMATCH"]
  AV -- yes --> SU{"Input suitable?"}
  SU -- no --> UM["UNSUPPORTED_MODALITY"]
  SU -- yes --> PRE[Preprocess] --> INF[Infer] --> VAL{"Output valid?"}
  VAL -- no --> MI["MODEL_OUTPUT_INVALID"]
  VAL -- yes --> MR["ModelRun and raw output"]
```

## Job lifecycle

```mermaid
stateDiagram-v2
  [*] --> QUEUED
  QUEUED --> VALIDATING
  VALIDATING --> PROCESSING
  VALIDATING --> ABSTAINED
  PROCESSING --> VERIFYING
  PROCESSING --> ABSTAINED
  VERIFYING --> AWAITING_REVIEW
  VERIFYING --> ABSTAINED
  AWAITING_REVIEW --> COMPLETED
  QUEUED --> FAILED
  VALIDATING --> FAILED
  PROCESSING --> FAILED
  VERIFYING --> FAILED
  QUEUED --> CANCELLED
  VALIDATING --> CANCELLED
  PROCESSING --> CANCELLED
  VERIFYING --> CANCELLED
  AWAITING_REVIEW --> CANCELLED
  COMPLETED --> [*]
  FAILED --> [*]
  CANCELLED --> [*]
  ABSTAINED --> [*]
```

The canonical transitions are in `packages/shared-contracts/state-machines/job-state.json`; this drawing is a copy.
