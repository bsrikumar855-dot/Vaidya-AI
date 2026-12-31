# Model Cards

One card per candidate model for V1. The machine-readable facts are in [model-service/manifests](../../model-service/manifests); a card adds context for people. The last two cards describe models that run locally and have been measured on synthetic data only. The others describe candidates that are not installed or evaluated.

| Card | Manifest | Availability |
| --- | --- | --- |
| [TorchXRayVision DenseNet-121](torchxrayvision-densenet121-res224-all.md) | `torchxrayvision-densenet121-res224-all` | `UNAVAILABLE` |
| [Document layout and OCR](document-layout-and-ocr.md) | `document-layout-and-ocr` | `UNAVAILABLE` |
| [Clinical NER](clinical-ner.md) | `clinical-ner` | `UNAVAILABLE` |
| [MedCPT retrieval family](medcpt.md) | `medcpt-query-encoder`, `medcpt-article-encoder`, `medcpt-cross-encoder` | `UNAVAILABLE` |
| [Entailment model](nli-entailment.md) | `nli-entailment` | `UNAVAILABLE` |
| [Installed OCR models](installed-ocr-rapidocr-ppocrv4.md) | none yet | Runs in E03 |
| [Installed retrieval models](installed-retrieval-bge-minilm.md) | none yet | E09 optional; E10 disabled by default |

A finished card states intended and unsupported use, training data and terms, preprocessing, our own evaluation with dataset, sample size and intervals, subgroup results, calibration and known failures. Upstream performance numbers are quoted only with their source and never as our results.
