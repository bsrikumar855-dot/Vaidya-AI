# OCR models installed: PP-OCRv4 as shipped by rapidocr-onnxruntime 1.4.4

Used by E03 (through `intelligence/engines/document/reading.py`) for pages without a text layer. There is no `ModelManifest` for these files yet, so E03 reports `OCR_MODEL_UNREGISTERED`.

## Files and checksums

Computed from the installed package on 2026-12-31. The three values equal the `SHA256` entries for `ch_PP-OCRv4_det_mobile`, `ch_PP-OCRv4_rec_mobile` and `ch_ppocr_mobile_v2.0_cls_mobile` in RapidOCR's [default_models.yaml](https://github.com/RapidAI/RapidOCR/blob/main/python/rapidocr/default_models.yaml).

| File in `rapidocr_onnxruntime/models/` | Task | SHA-256 |
| --- | --- | --- |
| `ch_PP-OCRv4_det_infer.onnx` | detection | `d2a7720d45a54257208b1e13e36a8479894cb74155a5efe29462512d42f49da9` |
| `ch_PP-OCRv4_rec_infer.onnx` | recognition | `48fc40f24f6d2a207a2b1091d3437eb3cc3eb6b676dc3ef9c37384005483683b` |
| `ch_ppocr_mobile_v2.0_cls_infer.onnx` | angle classification | `e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c` |

## Licence, as read on 2026-12-31

| Part | Licence | Read from |
| --- | --- | --- |
| Code | Apache-2.0 | RapidOCR `LICENSE`; package metadata |
| Weights | Apache-2.0; upstream copyright Baidu / PaddleOCR rights holders | RapidOCR [`python/MODEL_LICENSES.md`](https://github.com/RapidAI/RapidOCR/blob/main/python/MODEL_LICENSES.md); PaddleOCR `LICENSE` |
| Training data | **Not stated in what was read** | — |

The documents were read from the `main` branch (commit `7273a2a8f96e`), not from a tag matching 1.4.4. Because the training data terms are unknown, a manifest cannot set `license.verified: true`.

## Our measurement

Character error rate of E03 text against the text layer of the same synthetic PDF, 5 documents per variant, seed 20260101, bootstrap 95% interval over documents. Reproduce with `python evaluation/document/run.py OUT.json`; result files are not committed.

| Variant | CER | CER ignoring spaces |
| --- | --- | --- |
| Clean scan (200 dpi) | 0.064 (0.062 to 0.068) | 0.003 (0.003 to 0.004) |
| Degraded scan (80 dpi, blur, noise) | 0.110 (0.103 to 0.118) | 0.056 (0.052 to 0.061) |

Most errors on clean scans are lost spaces. On degraded scans only 7.5% of laboratory rows matched in every field and 1 of 6 reported units was wrong; no wrong value was reported.

## Limits

One synthetic layout in Helvetica; no handwriting, photographs, rotation or other languages. The intended use is software testing, not clinical transcription.
