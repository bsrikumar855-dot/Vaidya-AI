# Data Lifecycle

How stored data is created, retained and removed. Retention policy and legal wording belong to [DATA_RETENTION.md](../security/DATA_RETENTION.md). Platform case and artifact erasure, historical object-version deletion and offline restore replay cover the current PostgreSQL and object storage data. Intelligence, backup generation and rotation, and audit-log retention remain planned (SEC-10).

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

Apply the platform migrations. Provision a separate login with membership in the `vaidya_erasure` NOLOGIN group. If migrations lack permission to create roles, create the group before migration. Export `DATABASE_URL` for the maintenance login and the S3 settings for the bucket paired with the database. The credential needs to read the bucket's versioning status, read and delete keys in both artifact prefixes, and distinguish missing keys from denied access. For enabled or suspended versioning, it also needs `s3:ListBucketVersions` and `s3:DeleteObjectVersion`. Versioned deletes name exact version IDs and verify that data versions and delete markers are gone. [S3 version listing](https://docs.aws.amazon.com/AmazonS3/latest/API/API_ListObjectVersions.html) · [S3 deletion](https://docs.aws.amazon.com/AmazonS3/latest/API/API_DeleteObject.html)

Run `python -m app.services.retention --workspace WORKSPACE_UUID` to preview a batch. Pass `--apply --sweep` for bounded processing across batches. An interrupted or failed batch remains eligible. Add `--quarantine-days 7` to include expired pending or rejected uploads after the period is approved. Provider object locks or denied operations leave erasure queued. Keep other writers away from the two artifact prefixes during maintenance. [Scheduling instructions](../../infrastructure/retention/README.md)

### Replay erasure after restore

Keep the restored API, workers and timers offline. Restore a matching PostgreSQL and object-storage pair, run migrations, and freeze writes to the newer source or use an authoritative snapshot taken after the last possible hold or erasure request. Keep this source available independently of the backup being restored. A restore without a trustworthy newer source cannot recover changes made after the backup.

Set `RETENTION_SOURCE_DATABASE_URL` to the newer PostgreSQL database using a login that can assume `vaidya_erasure`. Replay reads it in a repeatable, read-only transaction. Set `DATABASE_URL` to the isolated restored database using an offline login with `vaidya_restore` and `vaidya_erasure` memberships. The API and scheduled login use no restore privileges. Set the S3 credential and bucket to the **restored** object store.

For every restored workspace, run `python -m app.services.retention_replay --workspace WORKSPACE_UUID` to preview. Review the counts, then add `--apply` to stage authoritative tombstones and legal holds and drain eligible work. If staging succeeds and the sweep needs another pass, continue with `python -m app.services.retention --workspace WORKSPACE_UUID --apply --sweep` against the restore target. Replaying again requeues completed records to catch reintroduced bytes.

Keep the environment offline if validation or deletion fails. Examples include target records the authoritative source does not recognize, and restored historical bytes for an erased artifact whose row is missing. Verify the PostgreSQL and object recovery points before retrying. An active hold leaves the request suspended and hidden. Restore replay covers platform rows and known artifact keys. Backup generation, rotation, lost-source recovery, and intelligence stores require separate controls.

The platform has no analysis records yet. Before introducing those records, coordinate cancellation, artifact dependencies, review and report preservation, and vector deletion with the intelligence division. Disable the corresponding erasure workflow until it covers those stores.

## Audit partitioning

`audit_events` blocks row deletion by design. Before retention is enforced, convert it to monthly range partitions on `created_at` (the primary key becomes `(id, created_at)`) and remove expired months with `DETACH PARTITION` and `DROP TABLE`, performed by an operator role and itself audited.

## Literature updates and retractions

A changed source is stored as a new row with a new `content_sha256`; old citations keep pointing to the text they quoted. When a source becomes retracted, find dependent claims through `claim_evidence.evidence_chunk_id`, flag them for re-verification, and show the retraction next to existing citations. Approved reports are never rewritten; a new version supersedes them.
