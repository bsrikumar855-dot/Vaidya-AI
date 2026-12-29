# ADR-0021: Durable execution and safety records

## Status

Proposed. The repository owner and both divisions must review before acceptance.

## Context

`BACKEND-020` covers four v1 contracts with no table in the original brief. FR-1101 needs engine execution history, FR-1102 needs replayable progress, and SAFE-10 needs a durable record when the safety gate stops execution at its budget. The document studio also needs to retrieve clinical entities with their source locations. [Database schema](../database/DATABASE_SCHEMA.md) · [Event contracts](../api/EVENT_CONTRACTS.md)

## Decision

Add four append-only PostgreSQL tables in the execution migration sequence. Apply the database schema's envelope, row-level security and tenant-key conventions. Preserve the v1 wire contracts.

| Table | Contract | Identity and constraints |
| --- | --- | --- |
| `engine_runs` | [EngineResult](../../packages/shared-contracts/schemas/v1/engine-result.schema.json) | Use `run_id` as the primary key. Link job-backed runs to a workflow run and retain engine id, version, status, start and completion times, execution mode, usage, safe errors and limitations. Keep optional model and confidence null when absent. Add the tenant-qualified foreign key from `model_runs.engine_run_id` to this table. |
| `safety_decisions` | [SafetyDecision](../../packages/shared-contracts/schemas/v1/safety-decision.schema.json) | Use the contract id. Store the originating gate run, decision, policy version, triggered rules, safe reason, subject ids and `requires_review = true`. The writer verifies subject ownership against its scoped inputs and candidate results, including subjects withheld from publication. |
| `job_events` | [JobEvent](../../packages/shared-contracts/schemas/v1/job-event.schema.json) | Use the contract id and a unique `(workspace_id, job_id, seq)` key for range reads. Link to the job through its tenant key. Require `seq >= 1` and persist only state and step events. |
| `clinical_entities` | [ClinicalEntity](../../packages/shared-contracts/schemas/v1/clinical-entity.schema.json) | Use the contract id. Store entity type, assertion, text, optional codes, source span, provenance, confidence, execution mode and limitations. Store the source artifact id as a tenant-qualified foreign key and validate that it matches the span and case. Retain `requires_review = true`, with reviewer decisions recorded separately. |

Validate records with the shared runtime parser and check their case and workspace against the authorized job and its inputs before writing. A tenant foreign key alone does not prove two records belong to the same case. Validate nested references against the case and authorized evidence separately. Keep reusable findings and evidence in their own tables and reconstruct permitted references when reading them. Restrict operation-specific output to documented data needed by the operation. Trace responses must exclude private reasoning, arbitrary prompts, raw provider payloads and clinical content blocked by the safety gate.

Commit engine and model records, safety decisions, permitted results, and the corresponding workflow checkpoint or state transition in one transaction for each committed step. Use the persisted step and attempt identity to reject duplicate commits after retry or worker redelivery. When a step produces a durable job event, assign its sequence under the job row lock and commit it with the checkpoint, state or cancellation change. Notify listeners after commit. Redis carries only a notification and replay reads PostgreSQL. [Integration architecture](../architecture/INTEGRATION_ARCHITECTURE.md)

Only the deterministic gate can produce the authoritative safety decision. A missing or invalid decision prevents publication. `ALLOW_FOR_REVIEW` can expose candidate content to the authorized review process. `ABSTAIN` and `BLOCK` publish the permitted decision and reason while withholding candidate content. A budget refusal records SAFE-10 and `BUDGET_EXCEEDED` in the corresponding safe error metadata. Approval requires the separate reviewer action in [ADR-0014](ADR-0014-human-review.md).

## Alternatives

- Embed each result in `workflow_runs.checkpoint`. This makes per-run history hard to query and mixes clinical payloads with recovery state.
- Store progress only in Redis. A restart would lose progress history and break SSE replay.
- Use the audit table for job and clinical records. Its identifiers-only retention and access rules differ from those of findings and execution traces.

## Rationale

Separate records support scoped queries, per-step recovery and exact event replay. Keeping them in PostgreSQL lets the platform publish progress only after it has recorded the underlying state.

## Consequences

- `BACKEND-009` will need an ordered migration and PostgreSQL tests for RLS, foreign keys, append-only rules and downgrade before merge. `BACKEND-007` and `BACKEND-008` own job-state and event behavior.
- `BACKEND-015` must test that the current trace schema can represent safe engine results without disclosing withheld content. Any necessary contract change follows the shared review procedure.
- Update the canonical database schema and its diagrams after approval. The four tables follow the retention and erasure design in the [data lifecycle specification](../database/DATA_LIFECYCLE.md).

## Review conditions

Claude Code reviews the workflow, run and subject references. The platform division reviews replay, transaction boundaries and access control. Before accepting the design, agree on the allowlisted trace fields, ownership of result projections and how worker attempts receive stable identities. The repository owner records acceptance in this ADR.
