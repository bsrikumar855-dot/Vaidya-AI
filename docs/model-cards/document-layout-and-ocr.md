# Document layout and OCR

Status: candidates, `UNAVAILABLE`. Used by E03 for FR-0401, FR-0402 and FR-0404.

Candidates are Docling (MIT) and PaddleOCR (Apache-2.0), both according to PyPI metadata read on 2026-12-29. Licences of the individual model weights they download are **not verified**. PyMuPDF, proposed for text extraction, is AGPL-3.0 or commercial and is blocked until the owner decides.

**Selection benchmark:** synthetic laboratory reports, digital and degraded, scored by exact value, unit and reference-range match, table cell F1 and recall of unreadable regions.

**Main risk:** a confidently misread digit or decimal point. A wrong value is worse than an `UNREADABLE` one, so the readability threshold is chosen to minimize wrong values.

**Not evaluated:** handwriting, rotated photos, languages other than English.
