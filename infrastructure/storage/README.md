# Object storage

SeaweedFS provides the S3 API locally; the reason for not using MinIO is in [ADR-0019](../../docs/decisions/ADR-0019-object-storage.md).

- `start.sh` runs a single node. It writes the S3 identity from `S3_ACCESS_KEY_ID` and `S3_SECRET_ACCESS_KEY` to container-local `/tmp`. The application's credentials are scoped to `S3_BUCKET`.
- `init-bucket.sh` creates `S3_BUCKET` once and can be repeated.

Anonymous requests are refused. The application must use only the S3 API so any compatible service can replace SeaweedFS.

With the backend storage settings exported in the current shell, run `python -m app.services.object_storage` from the project environment to probe authenticated bucket access and write, read and delete a small synthetic object. Backend readiness uses signed bucket access. The canary is an explicit operation and writes only into the health prefix.

Configure `CLAMD_HOST` and optionally `CLAMD_PORT` with a trusted private ClamAV daemon. Configure current signatures, `AlertExceedsMax yes`, and scan limits that cover 200 MiB files. Uploads are quarantined when the daemon is unavailable. The local Compose stack leaves the scanner endpoint optional. [ClamD INSTREAM protocol](https://docs.clamav.net/manual/Usage/ClamdProtocol.html)

The [artifact integration tests](../../backend/tests/test_artifacts.py) use `TEST_S3_ENDPOINT_URL`, `TEST_S3_BUCKET`, `TEST_S3_ACCESS_KEY_ID`, `TEST_S3_SECRET_ACCESS_KEY`, `TEST_CLAMD_HOST`, and `TEST_CLAMD_PORT`. Use a disposable private bucket and load a signature matching `VAIDYA-BENIGN-ARTIFACT-SCAN-FIXTURE` into the disposable scanner to exercise rejection.
