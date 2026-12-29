# Shared Contracts Handoff

What both divisions must know to build against each other without talking. Mechanics (files, commands): [package README](../../packages/shared-contracts/README.md). Decision: [ADR-0005](../decisions/ADR-0005-shared-contracts.md).

## Who produces and consumes what

| Contracts | Produced by | Consumed by |
| --- | --- | --- |
| Artifact, ClinicalCase, AnalysisRequest, ReviewRecord, AuditEvent | Platform (Codex) | Intelligence reads Artifact, AnalysisRequest |
| JobStatus, JobEvent | Platform worker shell | Frontend |
| EngineRequest | Orchestration | Engines |
| EngineResult, EngineError, ClinicalObservation, ClinicalEntity | Engines (Claude Code) | Orchestration, API, frontend |
| ModelManifest, ModelRun | Model service (Claude Code) | API, frontend |
| EvidenceSource, EvidenceChunk, Citation | Knowledge and retrieval (Claude Code) | API, frontend |
| ClinicalClaim, VerificationResult, Contradiction, SafetyDecision | Reasoning and safety engines (Claude Code) | API, frontend |
| WorkflowState, WorkflowRun, AgentRun | Orchestration (Claude Code) | Observatory, API |
| ClinicalReport | Report agent supplies content (Claude Code); platform versions, renders and exports (Codex) | Frontend |
| EvaluationResult | Evaluation engine (Claude Code) | Release gates |

## Guarantees the schemas enforce

- `UNAVAILABLE` and `NOT_IMPLEMENTED` results contain no findings, evidence, citations, output or confidence, and at least one error.
- Any engine finding sets `requires_review: true`.
- Confidence is null or states its method and whether it is calibrated.
- `SUPPORTED`, `REFUTED` and `CONFLICTING` need a verifier run and the matching citations.
- An unreadable observation carries no value. An observation that did not come from a model run needs a source span.
- A model is `AVAILABLE` only with a verified licence, source and checksum, and `WORKING` only with evaluation results.
- A report can be `APPROVED` only with a review record and `LIVE` execution.
- `COMPLETED` is reachable only from `AWAITING_REVIEW`, which is reachable only from `VERIFYING`.

## What the schemas cannot enforce

The receiving component must check these in code:

- `verifier_run_id` differs from `generator_run_id` (E19).
- `Citation.quoted_text` occurs verbatim in the chunk (E12).
- Every referenced id exists and belongs to the same workspace (API and repositories).
- `span.char_end` is not before `char_start`, and boxes stay inside the page (producer).
- A `ReviewRecord.reviewer_id` has the `clinician_reviewer` role (API).

## Identifiers and time

`id` identifies the object. `execution_id` is the workflow run that produced it, null for objects a user created directly. `correlation_id` comes from the originating request. `EngineResult` uses `run_id` as its identifier. `workspace_id` is absent from public knowledge (EvidenceSource, EvidenceChunk) and evaluation results, which belong to no tenant, and may be null in AuditEvent for system events. ModelManifest is global, and EngineError is embedded, so neither has the envelope.

Timestamps are RFC 3339 with an offset; write UTC.

## Changing a contract

| Change | Version | Requires |
| --- | --- | --- |
| Description or example only | Patch | Owner review |
| New optional field, new contract | Minor | Review by both divisions |
| New required field, removal, rename, stricter rule, new enum value | Major (`schemas/v2`) | ADR, review by both divisions, migration note |

Before the first persisted production data and with both divisions' agreement, a major change may instead edit v1 in place; record it in [INTEGRATION_LOG.md](../development/INTEGRATION_LOG.md).

Because unknown fields are rejected, an older consumer fails on a newer optional field. Merge contract changes to the common baseline first, then update consumers, then start producing the new field.

Merge contract changes on their own, before feature work that depends on them. Never copy a contract into another package.
