# ADR-0015: Chest X-ray as the first imaging scope

## Status

Proposed on 2026-12-29; awaiting validation.

## Context

Imaging breadth multiplies licensing, evaluation and safety work.

## Decision

V1 supports chest X-ray only (FR-0501 to FR-0504). CT, MRI and segmentation are V2; dermatology and pathology are V3. TorchXRayVision is a candidate, not a choice.

## Alternatives

- Several modalities at once.
- A general vision-language model: unsupported for specialised inference by the product philosophy.

## Rationale

Public research models and datasets exist, inputs are 2D, and CPU inference is plausible.

## Consequences

- Other modalities are rejected with `UNSUPPORTED_MODALITY`.
- Code licence does not settle the terms of weights or training data.

## Review conditions

Accept when a model has verified licence, checksum and an evaluation; revisit if none qualifies.
