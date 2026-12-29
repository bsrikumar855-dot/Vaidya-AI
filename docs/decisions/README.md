# Architecture Decision Records

`Accepted` means the decision governs the repository now. It does not mean the feature is built. `Proposed` decisions await the validation named in their review conditions.

| ADR | Decision | Status |
| --- | --- | --- |
| [ADR-0001](ADR-0001-modular-monolith.md) | Modular monolith | Accepted |
| [ADR-0002](ADR-0002-isolated-inference-workers.md) | Isolated inference workers | Accepted |
| [ADR-0003](ADR-0003-nextjs-frontend.md) | Next.js frontend | Accepted |
| [ADR-0004](ADR-0004-fastapi-backend.md) | FastAPI backend | Accepted |
| [ADR-0005](ADR-0005-shared-contracts.md) | Canonical JSON Schema contracts | Accepted |
| [ADR-0006](ADR-0006-postgresql-authoritative.md) | PostgreSQL as authoritative storage | Accepted |
| [ADR-0007](ADR-0007-qdrant-retrieval.md) | Qdrant for retrieval indexes | Accepted |
| [ADR-0008](ADR-0008-asynchronous-jobs.md) | Asynchronous job execution | Proposed |
| [ADR-0009](ADR-0009-langgraph-orchestration.md) | LangGraph for orchestration | Proposed |
| [ADR-0010](ADR-0010-model-registry.md) | Model registry and versioning | Accepted |
| [ADR-0011](ADR-0011-evidence-first-reasoning.md) | Evidence-first reasoning | Accepted |
| [ADR-0012](ADR-0012-independent-verification.md) | Independent verification | Accepted |
| [ADR-0013](ADR-0013-deterministic-safety.md) | Deterministic safety enforcement | Accepted |
| [ADR-0014](ADR-0014-human-review.md) | Mandatory human review | Accepted |
| [ADR-0015](ADR-0015-chest-xray-first.md) | Chest X-ray as the first imaging scope | Proposed |
| [ADR-0016](ADR-0016-development-data.md) | Synthetic and de-identified development data | Accepted |
| [ADR-0017](ADR-0017-division-ownership.md) | Claude Code and Codex ownership | Accepted |
| [ADR-0018](ADR-0018-git-worktrees.md) | Worktree-based parallel development | Accepted |
| [ADR-0019](ADR-0019-object-storage.md) | SeaweedFS for development object storage | Accepted |
| [ADR-0020](ADR-0020-workspace-tooling.md) | uv and npm workspaces at the root | Accepted |
| [ADR-0021](ADR-0021-durable-execution-records.md) | Durable execution and safety records | Proposed |

## Adding or changing a decision

Use the next number and the same seven headings. Do not rewrite an accepted decision: add a new ADR and mark the old one `Superseded by ADR-NNNN`. Decisions that touch shared contracts, safety or ownership need both division owners' review.
