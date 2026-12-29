# Object storage

SeaweedFS provides the S3 API locally; the reason for not using MinIO is in [ADR-0019](../../docs/decisions/ADR-0019-object-storage.md).

- `start.sh` runs a single node. It writes the S3 identity from `S3_ACCESS_KEY_ID` and `S3_SECRET_ACCESS_KEY` to container-local `/tmp`. The application's credentials are scoped to `S3_BUCKET`.
- `init-bucket.sh` creates `S3_BUCKET` once and can be repeated.

Anonymous requests are refused. The application must use only the S3 API so any compatible service can replace SeaweedFS.

With the backend storage settings exported in the current shell, run `python -m app.services.object_storage` from the project environment to probe authenticated bucket access and write, read and delete a small synthetic object. Backend readiness uses signed bucket access. The canary is an explicit operation and writes only into the health prefix.

Configure `CLAMD_HOST` and optionally `CLAMD_PORT` with a trusted private ClamAV daemon. Configure current signatures, `AlertExceedsMax yes`, and scan limits that cover 200 MiB files. Uploads are quarantined when the daemon is unavailable. The local Compose stack leaves the scanner endpoint optional. [ClamD INSTREAM protocol](https://docs.clamav.net/manual/Usage/ClamdProtocol.html)

The [artifact integration tests](../../backend/tests/test_artifacts.py) use `TEST_S3_ENDPOINT_URL`, `TEST_S3_BUCKET`, `TEST_S3_ACCESS_KEY_ID`, `TEST_S3_SECRET_ACCESS_KEY`, `TEST_CLAMD_HOST`, and `TEST_CLAMD_PORT`. Use a disposable private bucket and load a signature matching `VAIDYA-BENIGN-ARTIFACT-SCAN-FIXTURE` into the disposable scanner to exercise rejection.

## Reconcile quarantine copies

Apply migration `0007` and grant `vaidya_quarantine_cleanup` to a dedicated maintenance login. If the migration login cannot create roles, have an operator create the `NOLOGIN` group role before migrating. Set `DATABASE_URL` for the maintenance login and export the backend S3 settings for the bucket paired to that database. Scope object access to reads under `accepted/` and reads and deletes under `quarantine/` where the provider supports prefix policies. Configure permissions so the storage service can distinguish an absent quarantine key from denied access.

Run `python -m app.services.quarantine_cleanup --limit 25` to count the first batch without writing to either store. Add `--apply` to process the batch. If a quarantine copy exists, the command streams the accepted object, checks its size and SHA-256, deletes the quarantine copy and verifies that the key is absent. It records confirmation in PostgreSQL. An already absent quarantine key also counts as confirmed.

Pass the returned `next_after` as `--after` to continue a batch sequence. A nonzero `retry_needed` gives exit code 1, and those rows remain eligible for another sweep starting without `--after`. Stop cleanup during restores and coordinate it with any future change that can replace an accepted object.

The command covers current staging keys for accepted uploads only. Pending or rejected uploads, untracked objects, historical object versions, backups and case erasure follow their own retention policies.
