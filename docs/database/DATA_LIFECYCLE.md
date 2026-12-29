# Data Lifecycle

How stored data is created, retained and removed. Retention policy and legal wording belong to [DATA_RETENTION.md](../security/DATA_RETENTION.md). Platform case and artifact erasure are implemented for the current PostgreSQL and object storage data. Intelligence, backup and audit-log retention remain planned (SEC-10).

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

Archiving removes a case from the default list. Erasure is permanent and needs the `owner` or `admin` role. Artifact erasure is also available to the uploading researcher before analysis. The platform process is idempotent.

1. Record the request in PostgreSQL and hide the case, its artifacts and its cached creation response immediately.
2. Under a case lock, recheck the hold, erase the artifact from both storage prefixes and verify the keys are absent.
3. Clear the filename and retain the artifact tombstone. After every artifact is erased, clear the case title, replace its pseudonym and remove its access list and cached creation responses. Retain the case tombstone.
4. Record completion in the append-only audit trail with identifiers only.

If storage fails, the tombstones remain queued. The maintenance login completes the database changes after verifying storage. Backups expire on their own schedule. Restore automation must replay erasures before opening the service.

### Run platform erasure

Apply migration `0008`. Provision a separate login with membership in the `vaidya_erasure` NOLOGIN group. If migrations lack permission to create roles, create the group before migration. Export `DATABASE_URL` for the maintenance login and the S3 settings for the bucket paired with the database. The credential needs to read the bucket's versioning status, read and delete keys in both artifact prefixes, and distinguish missing keys from denied access.

Run `python -m app.services.retention --workspace WORKSPACE_UUID` to preview an operator batch. Pass `--apply` to process it, and repeat until there is no eligible work. For long queues, use `--after` with the returned `next_after`. Restart without a cursor to retry failures. Batch size defaults to 25 and accepts 1–100. Add `--quarantine-days 7` to include expired pending or rejected uploads after the period is approved. Use an unversioned bucket for this workflow. Erasure of historical versions, untracked keys and backup copies requires deployment-specific controls.

The platform has no analysis records yet. Before introducing those records, coordinate cancellation, artifact dependencies, review and report preservation, and vector deletion with the intelligence division. Disable the corresponding erasure workflow until it covers those stores.

## Audit partitioning

`audit_events` blocks row deletion by design. Before retention is enforced, convert it to monthly range partitions on `created_at` (the primary key becomes `(id, created_at)`) and remove expired months with `DETACH PARTITION` and `DROP TABLE`, performed by an operator role and itself audited.

## Literature updates and retractions

A changed source is stored as a new row with a new `content_sha256`; old citations keep pointing to the text they quoted. When a source becomes retracted, find dependent claims through `claim_evidence.evidence_chunk_id`, flag them for re-verification, and show the retraction next to existing citations. Approved reports are never rewritten; a new version supersedes them.
