# Intelligence implementation status

Branch `feature/claude-intelligence`. Last updated 2026-12-31 (code at `a51505d`). Research prototype: nothing here is clinically validated, and no medical imaging or clinical NLP model has been trained or run.

**20 of 59 Claude Code tasks are `WORKING`** (3 before), 27 `PARTIAL`, 3 `NOT_STARTED`, 9 `DEFERRED`. `WORKING` means the backlog acceptance criteria pass tests on synthetic data, several with model doubles. It does not mean the engine is complete, integrated with the platform or clinically useful. The backlog is the authority for task status.

## Engines

| Engine | Status | What runs | Main gap |
| --- | --- | --- | --- |
| E01 Ingestion | WORKING | Content sniffing, hash check, limits | No malware scan (platform) |
| E02 Privacy | PARTIAL | Rule-based identifier scan, redaction, classification | Names without a label, contact or kinship word are missed; DICOM redaction covers metadata only, not pixels |
| E03 Document | PARTIAL | PDF text layer, rapidocr OCR, lab rows | Degraded scans: half the lab values are missed and units are often garbled; no real table layout |
| E04 Clinical NLP | PARTIAL | Lexicon and context rules (`RULE_BASED_NER`) | Not a trained model; English only |
| E05 Normalization | WORKING | Unit conversion from a small table | Code mapping needs a supplied licensed terminology |
| E06 Imaging | PARTIAL | Format, DICOM and suitability checks | No model available; `segment_image` not implemented |
| E07 Research | PARTIAL | PubMed and Europe PMC connectors | One live search and fetch each; all sources stay disabled until their terms are reviewed |
| E08 Knowledge ingestion | PARTIAL | Licence gate, chunking, versioning | Qdrant adapter tested in memory only, never against a server |
| E09 Hybrid RAG | PARTIAL | BM25, fusion, dense when an embedder exists | Embedding model has no manifest; floors are uncalibrated; index in memory |
| E10 Reranking | PARTIAL | Quality grading; reranker interface | Reranker loaded once, not evaluated, no manifest |
| E11 Evidence graph | WORKING | Build and lineage in memory | No persistence |
| E12 Citation integrity | WORKING | Existence, verbatim, hash, retraction | Acceptance needs platform store |
| E13 Orchestration | PARTIAL | `start` through LangGraph | Resume works with memory and file stores; no database store or job lease; `cancel` is on the facade |
| E14 Model routing | PARTIAL | Provider and manifest selection | No model manifest is available |
| E15 Reasoning | WORKING | Claim decomposition, cited candidates | Needs a generator provider |
| E16 Fusion | PARTIAL | Exact code or label linking | No concept map |
| E17 Longitudinal | WORKING | Timeline, same-unit change | Depends on E05 unit codes |
| E18 Contradiction | PARTIAL | Rule conflicts, stance conflicts | One temporal rule; no NLI model |
| E19 Verification | PARTIAL | Different-model verdict with checked quotes | Small evaluation; no reranking step |
| E20 Uncertainty | PARTIAL | `assess` | `calibrate` not implemented |
| E21 Explainability | PARTIAL | Evidence trace | No saliency map |
| E22 Safety | WORKING | SAFE-01 to SAFE-12 | Authorization itself stays in the API |
| E23 Evaluation | WORKING | Classification metrics, run comparison | Calibration and performance suites absent |
| E24 Observability | WORKING | Content-free run summaries | No OpenTelemetry export |

## Agents

A01 to A08 are PARTIAL: deterministic coordinators with engine permissions, budgets, timeouts and retries (`intelligence/agents/`). They have no prompts of their own. A01 planning is a lookup of one registered graph per analysis type. A thread that times out cannot be killed.

## Models

| Model | State |
| --- | --- |
| Chest X-ray (TorchXRayVision DenseNet) | UNAVAILABLE. Not downloaded: needs owner approval ([model card](../model-cards/torchxrayvision-densenet121-res224-all.md)) |
| All other manifests | UNAVAILABLE |
| rapidocr PP-OCRv4 (bundled in the package) | Runs; has no manifest and its licence is not recorded yet |
| FastEmbed `BAAI/bge-small-en-v1.5`, `Xenova/ms-marco-MiniLM-L-6-v2` | Run locally; no manifests, licences not reviewed |
| Groq `openai/gpt-oss-120b`, Gemini `gemini-2.5-flash` | Called live with synthetic text only; not configured by default |

## Evidence (2026-12-29)

| Command | Result |
| --- | --- |
| `uv run pytest -q` | 478 passed, 25 skipped (database and live tests) |
| `uv run mypy` and `uv run ruff check .` | Passed |
| `npm test`, `npm run typecheck` | Passed |
| `python scripts/dev.py validate` | Passed |
| Live tests (`VAIDYA_LIVE_LLM=1`, `-k live`) | Passed before the audit fixes; the last run had 2 passed, 2 failed because the Groq daily limit (100 requests) was used up |

Independent audit: 15 findings ([report](../audits/INTELLIGENCE_AUDIT_REPORT.md)). Measurements are in the [benchmark report](../intelligence/BENCHMARK_REPORT.md). Not run: Docker build with the new dependencies, PostgreSQL-backed tests, load tests.

## Not started

CT, MRI, segmentation, dermatology, pathology, voice, multilingual, the other knowledge sources and database persistence adapters.
