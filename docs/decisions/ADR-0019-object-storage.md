# ADR-0019: SeaweedFS for development object storage

## Status

Accepted on 2026-12-29.

## Context

The brief asks for S3-compatible storage. MinIO, the usual choice, stopped publishing community images in October 2025, was archived in 2026 and its images left Docker Hub; pulling `minio/minio` failed here on 2026-12-29. Reports: [Vegard IT](https://vegardit.com/en/blog/minio-alternatives/), [StableBuild](https://www.stablebuild.com/blog/minio-images-disappeared-from-docker-hub).

## Decision

Use SeaweedFS (Apache-2.0) in Compose. Application code uses only the S3 API with a configurable endpoint.

## Alternatives

- Community MinIO fork: drop-in, but maintenance is uncertain.
- RustFS: young project.
- Garage: AGPL-3.0.
- Local filesystem: hides S3 behaviour.

## Rationale

Maintained, permissively licensed and available as an image.

## Consequences

- Its S3 coverage is not complete; versioning, object lock and presigned uploads need tests before use.
- Production may use any S3-compatible service.

## Review conditions

A needed S3 feature is missing, or a production provider is chosen.
