<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E01 Ingestion Engine

Turn an accepted upload into a trusted, hashed, typed artifact that downstream engines can process.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0302, FR-0501, SEC-04, SAFE-02 |
| Input | `EngineRequest` referring to `Artifact` |
| Output | `EngineResult` carrying `Artifact` |
| Dependencies | object storage |
| Models | none (deterministic) |

## Operations

- `inspect_artifact`: Detect true media type, page/frame count and modality from bytes.
- `split_document`: Create page-level references for long PDFs without copying content.

## Responsibilities

- Content-based type and modality detection
- SHA-256 verification against Artifact.sha256
- DICOM header and transfer-syntax inspection
- Input suitability decision per analysis type

## Not responsible for

- HTTP upload handling and malware scanning (platform)
- De-identification (E02)
- Text extraction (E03)

## Workflow

1. Load object by storage_key
2. Recompute and compare hash
3. Sniff type and parse container
4. Classify modality from container metadata
5. Emit accepted or rejected Artifact

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Type is not on the allow-list | `UNSUPPORTED_MEDIA_TYPE` | - | Reject artifact. |
| Modality has no registered engine | `UNSUPPORTED_MODALITY` | SAFE-02 | Reject artifact; name the supported modalities. |
| Container is corrupt, encrypted or hash differs | `VALIDATION_FAILED` | - | Reject artifact; never repair silently. |

## Ready when

- Object storage reachable
- Parser versions recorded

## Security

- Parse in a worker without network egress, with page, pixel and decompression limits
- Never trust client filename or content type

## Safety

- Ambiguous modality is rejected rather than guessed

## Metrics

- Type detection accuracy on a synthetic corpus
- Malformed-file rejection rate
- p95 latency per MB

## Acceptance criteria

- Mislabelled and decompression-bomb fixtures are rejected with the stated code
- Accepted artifacts keep the original hash

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
