# Data Lifecycle

How stored data is created, retained and removed. Retention policy and legal wording belong to [DATA_RETENTION.md](../security/DATA_RETENTION.md); this document covers mechanics. Except for the append-only audit log, **nothing here is implemented yet**; periods are proposals for the owner to confirm (SEC-10).

## Where data lives

| Store | Holds | If lost |
| --- | --- | --- |
| PostgreSQL | All authoritative records and artifact metadata | Restore from backup |
| Object storage | Uploads, explainability maps, report exports | Restore from backup; verify against `artifacts.sha256` |
| Qdrant | Embeddings of `evidence_chunks` | Rebuild from PostgreSQL |
| Redis | Queue messages, rate counters, short caches | Jobs re-enqueued from `analysis_jobs`; no unique data allowed |

## Retention

Periods and erasure order are defined only in [DATA_RETENTION.md](../security/DATA_RETENTION.md).

## Case erasure

Archiving hides a case and is reversible. Erasure is permanent, needs role `owner` or `admin`, and runs as an idempotent job:

1. Cancel running jobs and tombstone the case in PostgreSQL, which hides it at once.
2. Delete objects by `storage_key`, then confirm they are absent.
3. Delete case rows children first. Review records and report versions stay for the life of the workspace, as the retention policy requires.
4. Write `case.erased` to `audit_events`, with counts and identifiers only.

If step 2 fails the rows stay, so no object is orphaned without a record. Append-only tables need a dedicated erasure role for step 3; the application role cannot delete. Backups expire on their own schedule, so erased content remains in backups until then and restores must replay erasures from the audit log.

## Audit partitioning

`audit_events` blocks row deletion by design. Before retention is enforced, convert it to monthly range partitions on `created_at` (the primary key becomes `(id, created_at)`) and remove expired months with `DETACH PARTITION` and `DROP TABLE`, performed by an operator role and itself audited.

## Literature updates and retractions

A changed source is stored as a new row with a new `content_sha256`; old citations keep pointing to the text they quoted. When a source becomes retracted, find dependent claims through `claim_evidence.evidence_chunk_id`, flag them for re-verification, and show the retraction next to existing citations. Approved reports are never rewritten; a new version supersedes them.
