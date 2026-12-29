<!-- GENERATED from model-service/manifests/*.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# Model Registry

0 of 8 registered models are available. All entries below are candidates: nothing has been downloaded or evaluated. Each manifest in [model-service/manifests](../../model-service/manifests) follows the `ModelManifest` contract; `null` means not verified.

| Model | Family | Engines | Tasks | Release | Availability | Pending validation |
| --- | --- | --- | --- | --- | --- | --- |
| `clinical-ner` | medspaCy or biomedical transformer (undecided) | E04 | clinical_ner, assertion_status | V1 | `UNAVAILABLE` | version, checkpoint_source, license, checksum_sha256, input_format, hardware |
| `document-layout-and-ocr` | Docling and PaddleOCR (candidates) | E03 | layout_detection, table_structure, ocr | V1 | `UNAVAILABLE` | version, checkpoint_source, license, checksum_sha256, input_format, hardware |
| `medcpt-article-encoder` | MedCPT | E08 | passage_embedding | V1 | `UNAVAILABLE` | version, checkpoint_source, license, checksum_sha256, input_format, hardware |
| `medcpt-cross-encoder` | MedCPT | E10 | passage_reranking | V1 | `UNAVAILABLE` | version, checkpoint_source, license, checksum_sha256, input_format, hardware |
| `medcpt-query-encoder` | MedCPT | E09 | query_embedding | V1 | `UNAVAILABLE` | version, checkpoint_source, license, checksum_sha256, input_format, hardware |
| `medsam-vit-b` | MedSAM | E06 | prompted_segmentation | V2 | `UNAVAILABLE` | version, checkpoint_source, license, checksum_sha256, input_format, hardware |
| `nli-entailment` | Biomedical or general NLI model (undecided) | E18, E19 | textual_entailment | V1 | `UNAVAILABLE` | version, checkpoint_source, license, checksum_sha256, input_format, hardware |
| `torchxrayvision-densenet121-res224-all` | TorchXRayVision DenseNet-121 | E06 | chest_xray_multilabel_classification | V1 | `UNAVAILABLE` | version, checkpoint_source, license, checksum_sha256, hardware, license.training_data, evaluation_datasets |

## Release scope

- **V1**: chest X-ray classification, document parsing and OCR, clinical NER, retrieval, reranking and entailment.
- **V2**: task-specific CT and MRI models and segmentation. Only MedSAM is named so far.
- **V3**: dermatology, pathology and other imaging. No candidate has been named, so there is no manifest.

General LLMs (Groq, Gemini, OpenAI) are providers, not registered weights. They are configured through provider adapters and selected by E14; each call still records a `ModelReference`.

## From candidate to available

1. Verify the licence of code, weights and training data; set `license.verified` only after the owner accepts it.
2. Record the checkpoint source, version and SHA-256. Never commit weights.
3. Implement preprocessing in the model service and prove parity with the upstream reference.
4. Run the registered evaluation and store an `EvaluationResult` with its limits.
5. Write or update the [model card](../model-cards/README.md).
6. Empty `pending_validation` and set `availability: AVAILABLE`. The schema refuses this step while any earlier fact is missing.

A missing, unverified or mismatching checkpoint yields `MODEL_UNAVAILABLE` or `MODEL_CHECKSUM_MISMATCH`. Another model is never substituted (SAFE-01, FR-1302).
