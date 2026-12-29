# Object storage

SeaweedFS provides the S3 API locally; the reason for not using MinIO is in [ADR-0019](../../docs/decisions/ADR-0019-object-storage.md).

- `start.sh` runs a single node. It writes the S3 identity from `S3_ACCESS_KEY_ID` and `S3_SECRET_ACCESS_KEY` to the container's `/tmp`, so credentials never enter the repository or image.
- `init-bucket.sh` creates `S3_BUCKET` once and can be repeated.

Anonymous requests are refused. The application must use only the S3 API so any compatible service can replace SeaweedFS.
