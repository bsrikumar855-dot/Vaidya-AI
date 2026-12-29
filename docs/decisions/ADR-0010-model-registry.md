# ADR-0010: Model registry and versioning

## Status

Accepted on 2026-12-29.

## Context

Results are meaningless without knowing which weights produced them.

## Decision

Each model has a YAML manifest in `model-service/manifests` validated against `ModelManifest`. `AVAILABLE` requires verified licence, source, version and checksum; `WORKING` also requires an evaluation result. Unknown facts are null and listed as pending.

## Alternatives

- MLflow: useful when we train; excessive for a few pretrained models.
- Version constants in code: unauditable.

## Rationale

Rules are enforced by schema rather than convention (SAFE-01, SEC-11).

## Consequences

- Adding a model takes deliberate verification.
- No model is available today.

## Review conditions

Training or more than about ten live versions begins.
