# Project Context

Read this after [AGENTS.md](../../AGENTS.md). It holds the decisions every session needs; details live in the linked documents ([index](CONTEXT_INDEX.md)).

## What we are building

**Vaidya AI — Intelligence backed by evidence.** An evidence-first, multimodal clinical intelligence platform for research and education. It turns medical documents, images, claims and literature into structured, source-linked findings that are independently verified and reviewed by a person.

It is **not** a validated diagnostic system, an autonomous practitioner or an approved medical device, and nothing in the product or repository may suggest it is. Only synthetic or appropriately licensed de-identified data is allowed.

## Where things stand

Phase 0 (foundation) only. No medical functionality exists. `/capabilities` reports implementation status (engines and agents `SCAFFOLDED`, modules and models `NOT_STARTED`, nothing available); calling an engine returns `NOT_IMPLEMENTED`. Current detail: [IMPLEMENTATION_STATUS.md](../development/IMPLEMENTATION_STATUS.md). Phase 1 must not start until the foundation has been reviewed and approved by the repository owner.

No separate PRD was found in the repository. The requirements come from the [Phase 0 master brief](../product/source/PHASE_0_MASTER_BRIEF.md) and are registered in [requirements.yaml](../product/requirements.yaml). If a fuller PRD appears, reconcile it there first.

## Canonical sources

| Subject | Single source of truth | Generated from it |
| --- | --- | --- |
| Requirements | `docs/product/requirements.yaml` | `REQUIREMENTS_TRACEABILITY.md` |
| Backlog | `docs/development/backlog.yaml` | `MASTER_BACKLOG.md` |
| Shared contracts | `packages/shared-contracts/schemas/v1/*.schema.json` | Pydantic models, TypeScript types, bundle |
| Job state machine | `packages/shared-contracts/state-machines/job-state.json` | Python and TypeScript helpers |
| Engines | `intelligence/registry/engines.yaml` | `docs/intelligence/ENGINE_REGISTRY.md` |
| Runtime agents | `intelligence/registry/agents.yaml` | `docs/intelligence/AGENT_REGISTRY.md` |
| Models | `model-service/manifests/*.yaml` | `docs/intelligence/MODEL_REGISTRY.md` table |
| API | `docs/api/openapi.yaml` (`x-implementation-status` marks what exists) | — |
| Decisions | `docs/decisions/ADR-*.md` | — |

Edit the source, then run `make generate`. CI fails when generated files are stale.

## Architecture in one paragraph

A modular monolith: Next.js frontend → FastAPI backend (`/api/v1`) → Celery workers (Redis) that call the `intelligence` package in-process; heavy inference runs in the isolated `model-service`. PostgreSQL is authoritative. Qdrant holds rebuildable retrieval indexes. S3-compatible storage holds files. Contracts are JSON Schema. Safety rules are deterministic code that no agent can override.

Canonical flow: Input → Validation → Privacy Processing → Workflow Planning → Specialized Intelligence → Evidence Retrieval → Fusion → Candidate Findings → Independent Verification → Contradiction Detection → Safety Gate → Human Review → Report.

## Fixed vocabulary

- Execution modes: `LIVE`, `FIXTURE`, `UNAVAILABLE`.
- Job states: `QUEUED`, `VALIDATING`, `PROCESSING`, `VERIFYING`, `AWAITING_REVIEW`, `COMPLETED`, `FAILED`, `CANCELLED`, `ABSTAINED`. `COMPLETED` is reachable only through `VERIFYING` and `AWAITING_REVIEW`.
- Implementation status: `NOT_STARTED`, `PLANNED`, `SCAFFOLDED`, `IN_PROGRESS`, `PARTIAL`, `WORKING`, `BROKEN`, `BLOCKED`, `UNVERIFIED`, `DEFERRED`.
- Test status: passed, failed, skipped, blocked, not run.
- Roles: `owner`, `admin`, `clinician_reviewer`, `researcher`, `viewer`. Only `clinician_reviewer` may approve clinical content.
- Identifiers: modules `M01`–`M12`, engines `E01`–`E24`, agents `A01`–`A08`, workflows `WF-01`–`WF-20`, requirements `FR-/NFR-/SAFE-/SEC-/FND-`, decisions `ADR-NNNN`, tasks `ENGINE-001` and similar.

## Decisions that surprise people

- **SeaweedFS, not MinIO**: MinIO's community project is archived and its images have left Docker Hub ([ADR-0019](../decisions/ADR-0019-object-storage.md)).
- **PyMuPDF is AGPL-3.0 or commercial**: it must not be added until the owner decides on licensing ([BLOCKERS.md](../development/BLOCKERS.md)).
- **Python 3.11** and **TypeScript 6.0.x** are pinned for ecosystem compatibility ([TECH_STACK.md](../architecture/TECH_STACK.md)).
- **Pydantic models are not enough** at boundaries: cross-field safety rules live in JSON Schema, so call `vaidya_contracts.parse()` or `validate()`.
- The repository is **public** and has **no licence file**; choosing one is the owner's decision.

## Ownership

Claude Code owns the intelligence division, Codex owns the platform division. See [OWNERSHIP_MATRIX.md](../development/OWNERSHIP_MATRIX.md).
