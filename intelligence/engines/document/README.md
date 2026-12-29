<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E03 Document Intelligence Engine

Convert digital and scanned medical PDFs into text, layout and tables with exact page coordinates.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0401, FR-0402, FR-0404, FR-0405, SAFE-03 |
| Input | `EngineRequest` referring to `Artifact` |
| Output | `EngineResult` carrying `ClinicalObservation` |
| Dependencies | E01, E02, object storage |
| Models | document-layout-and-ocr |

## Operations

- `parse_document`: Text, layout blocks and tables with coordinates.
- `ocr_pages`: OCR for pages without a reliable text layer.
- `extract_lab_rows`: Raw laboratory rows from tables.

## Responsibilities

- Text-layer versus OCR decision per page
- Layout and table reconstruction
- Readability classification
- Source spans for every value

## Not responsible for

- Entity interpretation (E04)
- Unit conversion (E05)
- Clinical meaning

## Workflow

1. Check text layer quality
2. OCR where needed
3. Detect layout and tables
4. Attach normalized coordinates
5. Mark readability

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Region cannot be read | `OCR_UNREADABLE` | SAFE-03 | Emit an UNREADABLE observation with null value; continue with other regions (PARTIAL). |
| OCR model missing on a scanned page | `MODEL_UNAVAILABLE` | SAFE-01 | Digital pages may finish as PARTIAL; scanned pages are reported missing. |

## Ready when

- OCR and layout models registered
- Document library licences approved (PyMuPDF is AGPL-3.0 or commercial)

## Security

- Disable PDF scripts and external references
- Extracted text is untrusted data

## Safety

- Digits below the readability threshold are never completed or corrected by a language model

## Metrics

- Character and word error rate
- Table cell F1
- Lab value exact match
- Unreadable-region recall

## Acceptance criteria

- Every value resolves to a span whose text equals the page text
- Degraded scans yield UNREADABLE and not wrong digits

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
