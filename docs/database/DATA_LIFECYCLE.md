# Data Lifecycle

How stored data is created, retained and removed. Retention policy and legal wording belong to [DATA_RETENTION.md](../security/DATA_RETENTION.md); this document covers mechanics. Except for the append-only audit log, **nothing here is implemented yet**; periods are proposals for the owner to confirm (SEC-10).

## Where data lives

| Store | Holds | If lost |
| --- | --- | --- |
| PostgreSQL | All authoritative records and artifact metadata | Restore from backup |
| Object storage | Uploads, explainability maps, report exports | Restore from backup; verify against `artifacts.sha256` |
| Qdrant | Embeddings of `evidence_chunks` | Rebuild from PostgreSQL |
| Redis | Queue messages, rate counters, short caches | Jobs re-enqueued from `analysis_jobs`; no unique data allowed |

## Retention by class

| Class | Tables | Proposed period | Removal |
| --- | --- | --- | --- |
| Case content | cases, artifacts, observations, claims, claim_evidence, verification_results, contradictions, graph_*, reports, review_records | Until case erasure, or 90 days after archiving | Case erasure job |
| Execution metadata | analysis_jobs, workflow_runs, agent_runs, model_runs | With the case | Case erasure job |
| Audit | audit_events | 2 years | Detach expired partition |
| Identity | users, workspace_members | Account lifetime | Anonymise user, mark member `REMOVED` |
| Literature | knowledge_sources, evidence_chunks | While licensed and cited | Remove only when uncited; otherwise mark |
| Registry and evaluation | model_registry, evaluation_runs | Permanent | None |
| Rejected or abandoned uploads | artifacts and objects | 7 days | Sweeper |

## Case erasure

Archiving hides a case and is reversible. Erasure is permanent, needs role `owner` or `admin`, and runs as an idempotent job:

1. Cancel running jobs and mark the case as being erased.
2. Delete objects by `storage_key`, then confirm they are absent.
3. Delete rows children first: graph, reports, contradictions, citations, verification results, claims, observations, review records, runs, jobs, artifacts, case.
4. Write `case.erased` to `audit_events`, with counts and identifiers only.

If step 2 fails the rows stay, so no object is orphaned without a record. Append-only tables need a dedicated erasure role for step 3; the application role cannot delete. Backups expire on their own schedule, so erased content remains in backups until then and restores must replay erasures from the audit log.

## Audit partitioning

`audit_events` blocks row deletion by design. Before retention is enforced, convert it to monthly range partitions on `created_at` (the primary key becomes `(id, created_at)`) and remove expired months with `DETACH PARTITION` and `DROP TABLE`, performed by an operator role and itself audited.

## Literature updates and retractions

A changed source is stored as a new row with a new `content_sha256`; old citations keep pointing to the text they quoted. When a source becomes retracted, find dependent claims through `claim_evidence.evidence_chunk_id`, flag them for re-verification, and show the retraction next to existing citations. Approved reports are never rewritten; a new version supersedes them.
