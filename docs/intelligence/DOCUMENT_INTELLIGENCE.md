# Document Intelligence

Design for E03 and A02 (FR-0401, FR-0402, FR-0405). Status: NOT_STARTED. Flows: [WF-04](../architecture/WORKFLOWS.md#wf-04-medical-document-processing), [WF-05](../architecture/WORKFLOWS.md#wf-05-ocr-and-clinical-entity-extraction).

## Pipeline

1. **Open safely**: sandboxed worker, page and pixel limits, no script execution, encrypted files refused.
2. **Route each page**: text layer present and plausible → digital parsing; otherwise OCR. A garbled text layer counts as absent.
3. **Layout**: reading order, headings, tables with cell coordinates.
4. **OCR**: words, boxes and recognizer scores.
5. **Measurements**: associate analyte, value, unit, reference range and collection time from the same table row or sentence.
6. **Emit** observations with a `SourceSpan` each, then pass text to [clinical NLP](CLINICAL_NLP.md).

## Library choices

| Need | Proposed | Licence note |
| --- | --- | --- |
| Digital PDF text and coordinates | Docling, or `pypdfium2` if a lighter parser is enough | Docling is MIT; check its downloaded layout models separately |
| Named in the brief | PyMuPDF | **AGPL-3.0 or commercial.** Not to be added before the owner decides ([BLOCKERS.md](../development/BLOCKERS.md)) |
| OCR | PaddleOCR | Apache-2.0 code; model files need their own manifest and checksum |
| Browser viewer | PDF.js | Apache-2.0 |

Model files used for layout or OCR are models: they need manifests, checksums and no download at runtime.

## Readability

| Class | Meaning | Effect |
| --- | --- | --- |
| `READABLE` | Above the evaluated threshold and parsed consistently | Value kept |
| `UNCERTAIN` | Below threshold, or plausible alternatives such as 1.0 and 10 | Value kept, highlighted, review required |
| `UNREADABLE` | No reliable reading | `quantity` and `text_value` null (enforced by contract) |

Thresholds are set from evaluation per document type, not guessed. Recognizer scores are not medical confidence.

## Specific hazards

- Decimal points, `<` and `>` signs, superscripts and units split across lines.
- Reference ranges read as results; flags such as `H` and `L` read as text.
- Multi-column reports joined across columns; tables continued on the next page.
- Handwriting: out of scope for V1, always `UNREADABLE` or `UNCERTAIN`.
- Text that tells the system what to do: treated as data ([PROMPT_INJECTION_DEFENSE.md](../security/PROMPT_INJECTION_DEFENSE.md)).

## Evaluation

Character error rate, numeric-field exact match, unit exact match, table cell F1, span overlap and, most important, the rate of wrong values marked `READABLE`. The last one gates release.
