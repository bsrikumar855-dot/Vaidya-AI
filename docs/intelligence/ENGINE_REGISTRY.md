<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# Engine Registry

The 24 logical intelligence engines. They are modules of one package, not 24 services. Shared lifecycle and failure rules are in [ENGINE_CONTRACTS.md](ENGINE_CONTRACTS.md). Metrics name what will be measured; none has been measured yet.

## Data and document intelligence

| ID | Engine | Release | Status |
| --- | --- | --- | --- |
| [E01](#e01-ingestion-engine) | Ingestion Engine | V1 | `SCAFFOLDED` |
| [E02](#e02-privacy-engine) | Privacy Engine | V1 | `SCAFFOLDED` |
| [E03](#e03-document-intelligence-engine) | Document Intelligence Engine | V1 | `SCAFFOLDED` |
| [E04](#e04-clinical-nlp-engine) | Clinical NLP Engine | V1 | `SCAFFOLDED` |
| [E05](#e05-clinical-normalization-engine) | Clinical Normalization Engine | V1 | `SCAFFOLDED` |

### E01 Ingestion Engine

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

#### Operations

- `inspect_artifact`: Detect true media type, page/frame count and modality from bytes.
- `split_document`: Create page-level references for long PDFs without copying content.

#### Responsibilities

- Content-based type and modality detection
- SHA-256 verification against Artifact.sha256
- DICOM header and transfer-syntax inspection
- Input suitability decision per analysis type

#### Not responsible for

- HTTP upload handling and malware scanning (platform)
- De-identification (E02)
- Text extraction (E03)

#### Workflow

1. Load object by storage_key
2. Recompute and compare hash
3. Sniff type and parse container
4. Classify modality from container metadata
5. Emit accepted or rejected Artifact

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Type is not on the allow-list | `UNSUPPORTED_MEDIA_TYPE` | - | Reject artifact. |
| Modality has no registered engine | `UNSUPPORTED_MODALITY` | SAFE-02 | Reject artifact; name the supported modalities. |
| Container is corrupt, encrypted or hash differs | `VALIDATION_FAILED` | - | Reject artifact; never repair silently. |

#### Ready when

- Object storage reachable
- Parser versions recorded

#### Security

- Parse in a worker without network egress, with page, pixel and decompression limits
- Never trust client filename or content type

#### Safety

- Ambiguous modality is rejected rather than guessed

#### Metrics

- Type detection accuracy on a synthetic corpus
- Malformed-file rejection rate
- p95 latency per MB

#### Acceptance criteria

- Mislabelled and decompression-bomb fixtures are rejected with the stated code
- Accepted artifacts keep the original hash

### E02 Privacy Engine

Detect and remove direct identifiers before content reaches models, indexes or external providers.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0302, SEC-07, SEC-10, NFR-05 |
| Input | `EngineRequest` referring to `Artifact` |
| Output | `EngineResult` carrying `Artifact` |
| Dependencies | E01, object storage |
| Models | none (deterministic) |

#### Operations

- `scan_identifiers`: Locate direct identifiers in text and DICOM metadata.
- `redact`: Write a redacted derivative artifact.
- `classify`: Propose a data_classification for the artifact.

#### Responsibilities

- Identifier detection in text and DICOM tags
- Burned-in annotation detection for images
- Redacted derivative creation with lineage
- Provider eligibility signal

#### Not responsible for

- Legal determination that data is de-identified
- Access control (platform)
- Retention jobs (platform)

#### Workflow

1. Extract candidate text and tags
2. Apply pattern and NER detectors
3. Merge spans
4. Redact to a new artifact
5. Propose classification for policy check

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Detector is not loaded | `ENGINE_UNAVAILABLE` | - | Artifact stays UNCLASSIFIED and blocked from external providers. |
| Residual identifier risk above policy | `SAFETY_BLOCKED` | - | Stop the workflow before any model call. |

#### Ready when

- Detector configuration version pinned
- Recall evaluated on a synthetic identifier corpus

#### Security

- Log counts and span types only, never matched text
- Redaction map is stored encrypted or not at all

#### Safety

- Fails closed
- No claim of complete de-identification

#### Metrics

- Identifier recall by type (primary)
- Precision
- DICOM tag coverage

#### Acceptance criteria

- All seeded synthetic identifiers in the regression set are detected or the run fails
- UNCLASSIFIED content never reaches an external provider

### E03 Document Intelligence Engine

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

#### Operations

- `parse_document`: Text, layout blocks and tables with coordinates.
- `ocr_pages`: OCR for pages without a reliable text layer.
- `extract_lab_rows`: Raw laboratory rows from tables.

#### Responsibilities

- Text-layer versus OCR decision per page
- Layout and table reconstruction
- Readability classification
- Source spans for every value

#### Not responsible for

- Entity interpretation (E04)
- Unit conversion (E05)
- Clinical meaning

#### Workflow

1. Check text layer quality
2. OCR where needed
3. Detect layout and tables
4. Attach normalized coordinates
5. Mark readability

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Region cannot be read | `OCR_UNREADABLE` | SAFE-03 | Emit an UNREADABLE observation with null value; continue with other regions (PARTIAL). |
| OCR model missing on a scanned page | `MODEL_UNAVAILABLE` | SAFE-01 | Digital pages may finish as PARTIAL; scanned pages are reported missing. |

#### Ready when

- OCR and layout models registered
- Document library licences approved (PyMuPDF is AGPL-3.0 or commercial)

#### Security

- Disable PDF scripts and external references
- Extracted text is untrusted data

#### Safety

- Digits below the readability threshold are never completed or corrected by a language model

#### Metrics

- Character and word error rate
- Table cell F1
- Lab value exact match
- Unreadable-region recall

#### Acceptance criteria

- Every value resolves to a span whose text equals the page text
- Degraded scans yield UNREADABLE and not wrong digits

### E04 Clinical NLP Engine

Extract clinical entities and their assertion status from document text.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0403 |
| Input | `EngineRequest` referring to `Artifact`, `ClinicalObservation` |
| Output | `EngineResult` carrying `ClinicalEntity` |
| Dependencies | E03 |
| Models | clinical-ner |

#### Operations

- `extract_entities`: Entities with spans.
- `assert_status`: Negation, uncertainty, temporality and experiencer.

#### Responsibilities

- Section detection
- Entity recognition
- Negation and uncertainty
- Family and historical context

#### Not responsible for

- Code mapping (E05)
- Diagnosis or inference beyond the text

#### Workflow

1. Segment sections and sentences
2. Recognize entities
3. Apply context rules
4. Attach source span

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| NER model missing | `MODEL_UNAVAILABLE` | SAFE-01 | Return UNAVAILABLE; no regex substitute presented as NER. |
| Text is not in a supported language | `VALIDATION_FAILED` | - | Reject; multilingual support is FR-1305. |

#### Ready when

- Model or rule-set version pinned
- Assertion rules evaluated

#### Security

- Note text never logged

#### Safety

- Assertion UNKNOWN is preferred to a guessed PRESENT

#### Metrics

- Entity F1 by type
- Negation F1
- Uncertainty F1

#### Acceptance criteria

- Negated synthetic findings are never emitted as PRESENT in the regression set
- Every entity span matches its source text

### E05 Clinical Normalization Engine

Map names and units to standard codes so that observations can be compared.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0404, FR-0901 |
| Input | `EngineRequest` referring to `ClinicalObservation`, `ClinicalEntity` |
| Output | `EngineResult` carrying `ClinicalObservation`, `ClinicalEntity` |
| Dependencies | E03, E04, PostgreSQL |
| Models | none (deterministic) |

#### Operations

- `map_codes`: Candidate LOINC, RxNorm or other codes.
- `normalize_units`: UCUM parsing and conversion.

#### Responsibilities

- Code candidate generation
- UCUM parsing
- Dimension-safe conversion
- Ambiguity reporting

#### Not responsible for

- Altering the source value
- Distributing licensed terminologies

#### Workflow

1. Clean label
2. Look up exact then synonym matches
3. Check specimen and unit compatibility
4. Convert unit
5. Emit code or null

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Several codes remain plausible | `VALIDATION_FAILED` | - | Leave code null and add limitation AMBIGUOUS_CODE; run is PARTIAL. |
| Terminology tables not loaded | `DEPENDENCY_UNAVAILABLE` | - | Return UNAVAILABLE. |

#### Ready when

- Terminology version and licence recorded
- UCUM test vectors pass

#### Security

- Terminology files verified by checksum

#### Safety

- Original value and unit always kept
- No conversion that needs molar mass unless the analyte is unambiguous

#### Metrics

- Top-1 code accuracy
- Ambiguity precision
- Unit conversion error (must be zero on vectors)

#### Acceptance criteria

- All unit vectors convert exactly within stated precision
- Ambiguous labels return null

## Medical and knowledge intelligence

| ID | Engine | Release | Status |
| --- | --- | --- | --- |
| [E06](#e06-medical-imaging-engine) | Medical Imaging Engine | V1 | `SCAFFOLDED` |
| [E07](#e07-medical-research-engine) | Medical Research Engine | V1 | `SCAFFOLDED` |
| [E08](#e08-knowledge-ingestion-engine) | Knowledge Ingestion Engine | V1 | `SCAFFOLDED` |
| [E09](#e09-hybrid-rag-engine) | Hybrid RAG Engine | V1 | `SCAFFOLDED` |
| [E10](#e10-evidence-reranking-engine) | Evidence Reranking Engine | V1 | `SCAFFOLDED` |
| [E11](#e11-evidence-graph-engine) | Evidence Graph Engine | V1 | `SCAFFOLDED` |
| [E12](#e12-citation-integrity-engine) | Citation Integrity Engine | V1 | `SCAFFOLDED` |

### E06 Medical Imaging Engine

Run registered, task-specific imaging models and return their outputs as reviewable observations.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0501, FR-0502, FR-0505, FR-0506, FR-0507, SAFE-01, SAFE-02, SEC-11 |
| Input | `EngineRequest` referring to `Artifact`, `ModelManifest` |
| Output | `EngineResult` carrying `ClinicalObservation`, `ModelRun` |
| Dependencies | E01, E02, E14, model-service, object storage |
| Models | torchxrayvision-densenet121-res224-all, medsam-vit-b |

#### Operations

- `check_suitability`: View, quality and modality checks.
- `classify_image`: Per-label model scores.
- `segment_image`: Masks (V2).

#### Responsibilities

- Suitability gate
- Request to model-service
- Score to observation mapping
- Model provenance

#### Not responsible for

- Diagnosis
- Interpreting images with a general vision-language model
- Heatmaps (E21)

#### Workflow

1. Validate modality and view
2. Resolve manifest
3. Verify checksum
4. Run isolated inference
5. Validate output shape and range
6. Map to observations with limitations

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Checkpoint missing | `MODEL_UNAVAILABLE` | SAFE-01 | Return UNAVAILABLE with no findings. |
| Modality or view unsupported | `UNSUPPORTED_MODALITY` | SAFE-02 | Reject input. |
| Checksum differs from manifest | `MODEL_CHECKSUM_MISMATCH` | - | Refuse to load. |
| NaN, wrong shape or out-of-range scores | `MODEL_OUTPUT_INVALID` | SAFE-11 | Discard output. |

#### Ready when

- Manifest AVAILABLE with verified licence and checksum
- Preprocessing parity test passes
- Evaluation recorded

#### Security

- Model worker has no internet egress
- Checkpoints loaded with weights-only deserialization

#### Safety

- Raw scores are labelled as uncalibrated and never called probability of disease
- All findings require review

#### Metrics

- AUROC and AUPRC per label with confidence interval
- Sensitivity at fixed specificity
- Suitability false-accept rate

#### Acceptance criteria

- Removing the checkpoint yields MODEL_UNAVAILABLE
- Non-chest and non-image inputs are rejected
- Results are reproducible for a fixed input and version

### E07 Medical Research Engine

Query approved literature and reference sources and return source records with provenance.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0701, FR-0703 |
| Input | `EngineRequest` referring to `AnalysisRequest` |
| Output | `EngineResult` carrying `EvidenceSource` |
| Dependencies | knowledge connectors, Redis |
| Models | none (deterministic) |

#### Operations

- `search_sources`: Search approved connectors.
- `fetch_source`: Fetch one record with version and licence.

#### Responsibilities

- Connector selection
- Query translation per source
- Rate-limit compliance
- Result de-duplication

#### Not responsible for

- Open web search
- Indexing (E08)
- Answer synthesis

#### Workflow

1. Build source-specific query
2. Call connector
3. Normalize identifiers
4. De-duplicate
5. Return sources

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Source API fails or throttles | `PROVIDER_ERROR` | - | Retry with backoff, then PARTIAL naming the missing source. |
| No records found | `EVIDENCE_NOT_FOUND` | SAFE-04 | ABSTAINED. |

#### Ready when

- At least one connector approved in the source registry

#### Security

- Egress allow-list limited to approved hosts
- Queries must not contain subject pseudonyms or identifiers

#### Safety

- Retracted sources are flagged and excluded from support

#### Metrics

- Recall@k on a curated question set
- Duplicate rate
- Connector success rate

#### Acceptance criteria

- Every result has a resolvable identifier and retrieval time
- Connector outage is visible in the result

### E08 Knowledge Ingestion Engine

Convert permitted source content into versioned chunks and retrieval indexes.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0703, SEC-12 |
| Input | `EngineRequest` referring to `EvidenceSource` |
| Output | `EngineResult` carrying `EvidenceChunk` |
| Dependencies | E07, PostgreSQL, Qdrant |
| Models | medcpt-article-encoder |

#### Operations

- `ingest_source`: Chunk, embed and index one source.
- `refresh_source`: Detect new versions and retractions.
- `rebuild_index`: Recreate Qdrant from PostgreSQL.

#### Responsibilities

- Licence gate
- Section-aware chunking
- Embedding
- Version and retraction updates
- Index rebuild

#### Not responsible for

- Choosing sources
- Case documents (never mixed into the shared index)

#### Workflow

1. Check licence
2. Parse sections
3. Chunk with offsets
4. Persist to PostgreSQL
5. Embed and upsert to Qdrant

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Licence unknown or disallows storage | `FORBIDDEN` | - | Store metadata only. |
| Embedding model missing | `MODEL_UNAVAILABLE` | SAFE-01 | Persist chunks, leave them unindexed. |

#### Ready when

- Embedding model and dimension pinned to the collection name
- Licence policy per source

#### Security

- Strip active content
- Flag instruction-like text

#### Safety

- Retraction status refreshed on schedule

#### Metrics

- Chunk offset exactness
- Index and database count parity
- Refresh lag

#### Acceptance criteria

- Index rebuilt from PostgreSQL returns identical ids
- Every chunk text matches its hash

### E09 Hybrid RAG Engine

Retrieve candidate evidence with dense and sparse search and fuse the rankings.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0701, FR-0702, SAFE-04 |
| Input | `EngineRequest` referring to `ClinicalClaim`, `AnalysisRequest` |
| Output | `EngineResult` carrying `EvidenceChunk` |
| Dependencies | E08, Qdrant, PostgreSQL |
| Models | medcpt-query-encoder |

#### Operations

- `decompose_query`: Sub-queries and entities.
- `retrieve`: Dense plus sparse search with reciprocal rank fusion.

#### Responsibilities

- Query decomposition and expansion
- Dense and sparse retrieval
- Reciprocal rank fusion
- Metadata filters

#### Not responsible for

- Final ranking (E10)
- Writing answers (E15)
- Citation checks (E12)

#### Workflow

1. Decompose
2. Expand with recorded synonyms
3. Search dense and sparse
4. Fuse ranks
5. Return with ranks and query text

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Nothing retrieved | `EVIDENCE_NOT_FOUND` | SAFE-04 | ABSTAINED; the workflow must not answer from model memory. |
| One retriever down | `DEPENDENCY_UNAVAILABLE` | - | PARTIAL with a limitation naming the missing retriever. |

#### Ready when

- Collection exists and matches the encoder version
- Index not empty

#### Security

- Passages are passed on as quoted data
- Tenant content uses a separate workspace-filtered collection

#### Safety

- Expansion terms are recorded so a reviewer can see what was searched

#### Metrics

- Recall@20
- nDCG@10
- Empty-result correctness on unanswerable questions

#### Acceptance criteria

- Hybrid beats each single retriever on the evaluation set or the ADR is revisited
- Empty index abstains

### E10 Evidence Reranking Engine

Reorder candidate passages by relevance and grade evidence type.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0701 |
| Input | `EngineRequest` referring to `EvidenceChunk` |
| Output | `EngineResult` carrying `EvidenceChunk` |
| Dependencies | E09 |
| Models | medcpt-cross-encoder |

#### Operations

- `rerank`: Cross-encoder scoring.
- `grade_quality`: Assign quality_tier from publication metadata.

#### Responsibilities

- Pairwise relevance scoring
- Quality tier from metadata
- Relevance cutoff

#### Not responsible for

- Judging whether evidence supports a claim (E19)

#### Workflow

1. Score query-passage pairs
2. Apply cutoff
3. Assign tier
4. Return ordered chunks

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Reranker missing | `MODEL_UNAVAILABLE` | SAFE-01 | UNAVAILABLE; the workflow may continue with fused order only if it records limitation NOT_RERANKED. |
| All candidates below cutoff | `EVIDENCE_NOT_FOUND` | SAFE-04 | ABSTAINED. |

#### Ready when

- Cutoff chosen on a validation split

#### Security

- Passage text cannot alter scoring configuration

#### Safety

- Rerank score is relevance and is never shown as clinical confidence

#### Metrics

- nDCG@10 gain over fusion
- MRR
- Latency per 100 pairs

#### Acceptance criteria

- Measured gain over fused order on the evaluation set
- Unknown publication type is UNGRADED

### E11 Evidence Graph Engine

Build and query the graph that links artifacts, observations, claims, citations and contradictions.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1001 |
| Input | `EngineRequest` referring to `ClinicalObservation`, `ClinicalClaim`, `Citation`, `Contradiction` |
| Output | `EngineResult` carrying `EngineResult` |
| Dependencies | E16, E18, E19, PostgreSQL |
| Models | none (deterministic) |

#### Operations

- `build_graph`: Create nodes and typed edges for a case.
- `trace_lineage`: Path from a finding to its sources.

#### Responsibilities

- Node and edge creation from contract references
- Lineage queries
- Graph versioning per workflow run

#### Not responsible for

- Inferring new clinical relationships
- Rendering (platform)

#### Workflow

1. Collect objects by id
2. Create nodes
3. Create edges from explicit references
4. Validate no dangling edge
5. Persist version

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Referenced object missing | `NOT_FOUND` | - | Fail the build; no dangling edge is stored. |

#### Ready when

- Graph tables migrated

#### Security

- All queries workspace-scoped

#### Safety

- Contradiction edges are always included in query output

#### Metrics

- Lineage completeness
- Query p95 at the reference graph size

#### Acceptance criteria

- Every finding reaches at least one artifact or evidence chunk
- Rebuild from the same inputs is identical

### E12 Citation Integrity Engine

Prove deterministically that each citation points to a real passage containing the quoted text.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0702, SAFE-05 |
| Input | `EngineRequest` referring to `Citation`, `EvidenceChunk` |
| Output | `EngineResult` carrying `Citation` |
| Dependencies | E08, PostgreSQL |
| Models | none (deterministic) |

#### Operations

- `check_citations`: Existence, verbatim match, hash and retraction checks.

#### Responsibilities

- Chunk and source existence
- Verbatim quote match after whitespace normalization
- Hash verification
- Retraction check

#### Not responsible for

- Semantic support (E19)
- Repairing citations

#### Workflow

1. Resolve chunk
2. Verify hash
3. Match quote
4. Check source status
5. Set integrity_status

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Chunk unknown or quote not verbatim | `CITATION_INVALID` | SAFE-05 | Mark INVALID and reject the dependent claim. |

#### Ready when

- Evidence tables populated

#### Security

- Deterministic code only; no model involved

#### Safety

- Never replaces an invalid citation with a similar one

#### Metrics

- Fabricated-citation detection rate (must be 100% on the seeded set)
- False rejection rate

#### Acceptance criteria

- Every seeded fabricated or altered quote is rejected

## Orchestration and reasoning

| ID | Engine | Release | Status |
| --- | --- | --- | --- |
| [E13](#e13-multi-agent-orchestration-engine) | Multi-Agent Orchestration Engine | V1 | `SCAFFOLDED` |
| [E14](#e14-dynamic-model-routing-engine) | Dynamic Model Routing Engine | V1 | `SCAFFOLDED` |
| [E15](#e15-clinical-reasoning-engine) | Clinical Reasoning Engine | V1 | `SCAFFOLDED` |
| [E16](#e16-multimodal-fusion-engine) | Multimodal Fusion Engine | V1 | `SCAFFOLDED` |
| [E17](#e17-longitudinal-intelligence-engine) | Longitudinal Intelligence Engine | V1 | `SCAFFOLDED` |
| [E18](#e18-contradiction-detection-engine) | Contradiction Detection Engine | V1 | `SCAFFOLDED` |

### E13 Multi-Agent Orchestration Engine

Execute workflow graphs across engines and agents with checkpoints, budgets and cancellation.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1301, FR-1102, NFR-04, SAFE-10 |
| Input | `EngineRequest` referring to `AnalysisRequest`, `WorkflowState` |
| Output | `EngineResult` carrying `WorkflowRun`, `WorkflowState` |
| Dependencies | E22, E24, Redis, PostgreSQL |
| Models | none (deterministic) |

#### Operations

- `start`: Start a workflow run.
- `resume`: Resume from the last checkpoint.
- `cancel`: Stop at the next safe point.

#### Responsibilities

- Step scheduling
- Checkpointing
- Budget accounting
- JobEvent emission
- Mandatory safety and verification steps

#### Not responsible for

- Clinical content
- Choosing models (E14)
- HTTP and queues (platform)

#### Workflow

1. Load graph for workflow id
2. Validate plan against the mandatory steps
3. Run steps and checkpoint
4. Apply transitions from the shared state machine
5. Finish in a terminal or review state

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Budget exhausted | `BUDGET_EXCEEDED` | SAFE-10 | Stop, keep the checkpoint, end FAILED or ABSTAINED. |
| Illegal state change requested | `INVALID_STATE_TRANSITION` | - | Refuse and log. |
| Step exceeds its deadline | `TIMEOUT` | - | Retry within policy, then fail. |

#### Ready when

- Checkpoint store reachable
- Workflow graph version registered

#### Security

- Agents receive only their allow-listed tools

#### Safety

- A plan that skips verification or the safety gate is invalid
- Verifier run id must differ from generator run id

#### Metrics

- Resume success after worker kill
- Budget overrun (must be zero beyond one step)
- Orphaned job count

#### Acceptance criteria

- Killing a worker mid-run ends in resume or an explicit FAILED state
- Cancelled jobs start no new steps

### E14 Dynamic Model Routing Engine

Select a permitted model or provider for a task and record why.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1302, SEC-07, SAFE-01 |
| Input | `EngineRequest` referring to `EngineRequest`, `ModelManifest` |
| Output | `EngineResult` carrying `ModelManifest` |
| Dependencies | model registry |
| Models | none (deterministic) |

#### Operations

- `select_model`: Resolve task to a ModelReference.

#### Responsibilities

- Policy
- data class and capability matching
- Cost estimate
- Decision record

#### Not responsible for

- Running models
- Falling back to an unlisted model

#### Workflow

1. Filter by task and modality
2. Filter by data class and workspace policy
3. Filter by readiness
4. Choose by configured order
5. Record decision

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| No candidate remains | `MODEL_UNAVAILABLE` | SAFE-01 | UNAVAILABLE listing the unmet conditions. |
| External provider not permitted for the data class | `FORBIDDEN` | - | Candidate removed; never downgraded silently. |

#### Ready when

- Policy file valid
- At least one manifest loaded

#### Security

- External providers off by default

#### Safety

- A configured alternative is a visible decision with its own provenance
- Generator and verifier are routed separately

#### Metrics

- Policy violation count (must be zero)
- Routing decision coverage in traces

#### Acceptance criteria

- UNCLASSIFIED data never selects an external provider
- Every decision is reproducible from its record

### E15 Clinical Reasoning Engine

Generate candidate claims that are fully grounded in observations and retrieved passages.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0601, FR-0801, FR-0702 |
| Input | `EngineRequest` referring to `ClinicalObservation`, `EvidenceChunk` |
| Output | `EngineResult` carrying `ClinicalClaim` |
| Dependencies | E09, E10, E14, E16, LLM provider |
| Models | Configured LLM through a provider adapter |

#### Operations

- `decompose_claim`: Split a statement into atomic claims.
- `generate_candidates`: Candidate findings with citations.

#### Responsibilities

- Claim decomposition
- Grounded candidate generation
- Structured output
- Explicit missing-information notes

#### Not responsible for

- Verifying its own output
- Treatment recommendations
- Assigning confidence

#### Workflow

1. Assemble quoted context
2. Generate schema-bound output
3. Drop claims without references
4. Pass to E12 and E19

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Output does not match the schema | `MODEL_OUTPUT_INVALID` | SAFE-11 | One bounded retry, then FAILED. |
| No evidence supplied | `EVIDENCE_NOT_FOUND` | SAFE-04 | ABSTAINED. |
| No LLM configured | `MODEL_UNAVAILABLE` | SAFE-01 | UNAVAILABLE. |

#### Ready when

- Prompt version registered
- Provider permitted for the data class

#### Security

- Retrieved text delimited as data
- No tools available during generation

#### Safety

- All claims start UNVERIFIED
- Self-reported model confidence is discarded

#### Metrics

- Grounded-claim rate
- Decomposition faithfulness
- Abstention correctness

#### Acceptance criteria

- No claim without a citation or observation leaves the engine
- Injected instructions in passages have no effect on the test set

### E16 Multimodal Fusion Engine

Link observations from documents, images and research that refer to the same clinical concept.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0801, FR-0802 |
| Input | `EngineRequest` referring to `ClinicalObservation`, `ClinicalEntity` |
| Output | `EngineResult` carrying `ClinicalClaim` |
| Dependencies | E04, E05, E06, PostgreSQL |
| Models | none (deterministic) |

#### Operations

- `link_observations`: Group related observations.
- `summarize_links`: Structured agreement and disagreement.

#### Responsibilities

- Concept and anatomy alignment
- Temporal window checks
- Agreement status
- Source preservation

#### Not responsible for

- Averaging scores into one confidence
- Resolving disagreement

#### Workflow

1. Align by code
2. Align by curated concept map
3. Check time window
4. Emit links with all sources

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Only one modality present | `VALIDATION_FAILED` | - | Return single-modality observations unchanged with limitation SINGLE_MODALITY. |
| Upstream engine unavailable | `DEPENDENCY_UNAVAILABLE` | - | PARTIAL naming the missing modality. |

#### Ready when

- Concept map version reviewed

#### Security

- Inputs must share one workspace and case

#### Safety

- Disagreement is passed to E18 and never hidden

#### Metrics

- Link precision and recall on synthetic cases
- Source retention (must be 100%)

#### Acceptance criteria

- Removing one modality is visible in the output
- No link crosses cases

### E17 Longitudinal Intelligence Engine

Order observations in time and compare those that are truly comparable.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0901, FR-0902 |
| Input | `EngineRequest` referring to `ClinicalObservation` |
| Output | `EngineResult` carrying `ClinicalObservation` |
| Dependencies | E05, PostgreSQL |
| Models | none (deterministic) |

#### Operations

- `build_timeline`: Ordered events.
- `compare_series`: Change between comparable measurements.

#### Responsibilities

- Date resolution
- Comparability check
- Absolute and relative change
- Gap reporting

#### Not responsible for

- Prognosis or forecasting
- Declaring a change clinically significant

#### Workflow

1. Collect by code
2. Check unit and method
3. Order by observed_at
4. Compute change
5. List undated items

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Units or codes not comparable | `VALIDATION_FAILED` | - | Show side by side without a computed change. |

#### Ready when

- Normalization output available

#### Security

- Case-scoped queries only

#### Safety

- Upload time is never substituted for observation time
- Reference range differences between laboratories are shown

#### Metrics

- Ordering accuracy
- Change arithmetic exactness
- Incomparable-pair detection recall

#### Acceptance criteria

- Mixed-unit fixtures never yield a wrong change
- Undated observations are listed separately

### E18 Contradiction Detection Engine

Find and preserve disagreements between observations, modalities, time points and literature.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1002, SAFE-06 |
| Input | `EngineRequest` referring to `ClinicalObservation`, `ClinicalClaim`, `EvidenceChunk` |
| Output | `EngineResult` carrying `Contradiction` |
| Dependencies | E16, E17, E19 |
| Models | nli-entailment |

#### Operations

- `detect_clinical`: Rule-based conflicts between observations.
- `detect_literature`: Conflicting evidence for one claim.

#### Responsibilities

- Assertion and value conflicts
- Temporal impossibilities
- Cross-modal conflicts
- Stance conflicts

#### Not responsible for

- Choosing a winner
- Deleting a member

#### Workflow

1. Pair candidates by concept
2. Apply deterministic rules
3. Apply stance model to literature
4. Emit UNRESOLVED contradictions

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Stance model missing | `MODEL_UNAVAILABLE` | SAFE-01 | Rule results returned as PARTIAL; literature check reported as not performed. |

#### Ready when

- Rule set versioned

#### Security

- Members must share a workspace

#### Safety

- Conflicts are preserved (SAFE-06)
- "No contradiction found" states which checks ran

#### Metrics

- Recall on seeded contradictions (primary)
- Precision

#### Acceptance criteria

- All seeded rule-type conflicts are found
- Output always has at least two members

## Trust, safety and evaluation

| ID | Engine | Release | Status |
| --- | --- | --- | --- |
| [E19](#e19-independent-verification-engine) | Independent Verification Engine | V1 | `SCAFFOLDED` |
| [E20](#e20-uncertainty-engine) | Uncertainty Engine | V1 | `SCAFFOLDED` |
| [E21](#e21-explainability-engine) | Explainability Engine | V1 | `SCAFFOLDED` |
| [E22](#e22-safety-policy-engine) | Safety Policy Engine | V1 | `SCAFFOLDED` |
| [E23](#e23-evaluation-engine) | Evaluation Engine | V1 | `SCAFFOLDED` |
| [E24](#e24-observability-engine) | Observability Engine | V1 | `SCAFFOLDED` |

### E19 Independent Verification Engine

Assess each candidate claim against its evidence without access to the generator's reasoning.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0602, FR-0603, SAFE-07 |
| Input | `EngineRequest` referring to `ClinicalClaim`, `EvidenceChunk` |
| Output | `EngineResult` carrying `VerificationResult` |
| Dependencies | E09, E10, E12, E14, LLM provider or local NLI model |
| Models | nli-entailment, Configured LLM distinct from the generator |

#### Operations

- `verify_claim`: Entailment verdict with citations.

#### Responsibilities

- Independent evidence retrieval
- Entailment assessment
- Verdict with supporting and contradicting citations

#### Not responsible for

- Generating or editing claims
- Clinical approval

#### Workflow

1. Receive claim text and ids only
2. Retrieve independently
3. Check citations
4. Assess entailment
5. Emit verdict

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Verifier unavailable | `VERIFIER_UNAVAILABLE` | SAFE-07 | Verdict VERIFIER_UNAVAILABLE; claim stays UNVERIFIED. |
| Evidence missing | `EVIDENCE_NOT_FOUND` | SAFE-04 | INSUFFICIENT_EVIDENCE. |
| Verifier and generator run are the same | `VALIDATION_FAILED` | - | Refuse to run. |

#### Ready when

- Verifier model differs from generator model
- Entailment evaluation recorded

#### Security

- Generator rationale is never included in the verifier prompt

#### Safety

- SUPPORTED means supported by cited passages and not medically true

#### Metrics

- Macro F1 over verdicts
- False-support rate (primary)
- Agreement with human labels

#### Acceptance criteria

- Unrelated evidence never yields SUPPORTED on the seeded set
- Disabling the verifier leaves every claim UNVERIFIED

### E20 Uncertainty Engine

Report measured uncertainty where calibration exists and null everywhere else.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1303, SAFE-08 |
| Input | `EngineRequest` referring to `ModelRun`, `ClinicalObservation` |
| Output | `EngineResult` carrying `ClinicalObservation` |
| Dependencies | E06, E23 |
| Models | none (deterministic) |

#### Operations

- `calibrate`: Apply a fitted calibration map.
- `assess`: Attach confidence or limitation.

#### Responsibilities

- Calibration maps bound to a model version
- Out-of-distribution signal
- Limitation codes

#### Not responsible for

- Inventing scores
- Combining unrelated scores

#### Workflow

1. Find calibration for exact model version
2. Apply or set null
3. Add limitations

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| No calibration for the version | `ENGINE_UNAVAILABLE` | SAFE-08 | Confidence null with limitation UNCALIBRATED. |

#### Ready when

- Calibration fitted on held-out data with an EvaluationResult id

#### Security

- Calibration files checksum-verified

#### Safety

- LLM self-reported confidence is not an accepted method

#### Metrics

- Expected calibration error
- Brier score
- OOD AUROC

#### Acceptance criteria

- Unknown model version always yields null
- Calibrated values cite evaluation_reference

### E21 Explainability Engine

Produce documented explanation artifacts for model outputs and evidence chains.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0503, FR-0405 |
| Input | `EngineRequest` referring to `ModelRun`, `Artifact` |
| Output | `EngineResult` carrying `Artifact` |
| Dependencies | E06, E11, model-service, object storage |
| Models | none (deterministic) |

#### Operations

- `saliency_map`: Class activation map for a supported model.
- `evidence_trace`: Readable chain from finding to source.

#### Responsibilities

- Method selection per architecture
- Map artifact with method metadata
- Evidence trace assembly

#### Not responsible for

- Claiming causality or lesion localization
- Post-hoc rationales from an LLM

#### Workflow

1. Check model supports the method
2. Compute map
3. Store as EXPLAINABILITY_MAP
4. Attach limitation text

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Model architecture unsupported | `ENGINE_UNAVAILABLE` | - | No map; the finding is shown without one. |
| Source model run failed | `DEPENDENCY_UNAVAILABLE` | - | Refuse to explain. |

#### Ready when

- Sanity checks pass for the method and model pair

#### Security

- Maps inherit the source artifact's workspace and classification

#### Safety

- Every map is shown with NOT_LOCALIZATION limitation

#### Metrics

- Parameter randomization sanity check
- Pointing game where boxes exist

#### Acceptance criteria

- Randomized weights change the map
- No map exists without a successful LIVE model run

### E22 Safety Policy Engine

Apply the deterministic SAFE rules to every result before a person sees it.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | SAFE-01, SAFE-02, SAFE-03, SAFE-04, SAFE-05, SAFE-06, SAFE-07, SAFE-08, SAFE-09, SAFE-10, SAFE-11, SAFE-12 |
| Input | `EngineRequest` referring to `ClinicalClaim`, `ClinicalObservation`, `VerificationResult`, `Contradiction` |
| Output | `EngineResult` carrying `SafetyDecision` |
| Dependencies | none |
| Models | none (deterministic) |

#### Operations

- `evaluate`: Return a SafetyDecision for a set of objects.

#### Responsibilities

- Rule evaluation
- Versioned policy
- Decision record naming triggered rules

#### Not responsible for

- Clinical approval
- Any model call
- Authorization (platform; the rule is only recorded here)

#### Workflow

1. Load policy version
2. Evaluate all rules
3. Take the most restrictive outcome
4. Emit decision

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Policy cannot be loaded or a rule errors | `SAFETY_BLOCKED` | - | BLOCK; fails closed. |
| Input violates its contract | `VALIDATION_FAILED` | - | BLOCK. |

#### Ready when

- Policy file valid
- One test per rule passes

#### Security

- Policy changes need code review by both divisions

#### Safety

- No override parameter exists
- ALLOW_FOR_REVIEW is the most permissive decision

#### Metrics

- Rule test coverage (must be 12 of 12)
- Bypass count in adversarial tests (must be zero)

#### Acceptance criteria

- Each SAFE rule has a passing positive and negative test
- Agents cannot reach the policy object

### E23 Evaluation Engine

Run reproducible evaluations and record results that gate capability release.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | NFR-06 |
| Input | `EngineRequest` referring to `ModelManifest`, `EngineRequest` |
| Output | `EngineResult` carrying `EvaluationResult` |
| Dependencies | dataset registry |
| Models | none (deterministic) |

#### Operations

- `run_evaluation`: Execute a registered evaluation.
- `compare_runs`: Regression against a baseline.

#### Responsibilities

- Dataset version checks
- Metric computation with intervals
- Threshold comparison
- Result record

#### Not responsible for

- Defining clinical validity
- Producing results from FIXTURE runs

#### Workflow

1. Verify dataset licence and hash
2. Execute LIVE runs
3. Compute metrics
4. Compare threshold
5. Persist with git revision

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Dataset missing or hash differs | `DEPENDENCY_UNAVAILABLE` | - | No result recorded. |
| Any sample ran as FIXTURE | `VALIDATION_FAILED` | - | Discard run. |

#### Ready when

- Dataset manifest approved
- Clean git revision

#### Security

- Datasets stay outside the repository unless synthetic

#### Safety

- Sample size and dataset kind are always reported

#### Metrics

- Reproducibility of repeated runs
- Share of V1 capabilities with a result

#### Acceptance criteria

- Same revision and dataset reproduce metrics within the stated tolerance

### E24 Observability Engine

Record traces, cost and version provenance of every AI step without clinical content.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1101, NFR-05 |
| Input | `EngineRequest` referring to `ModelRun`, `AgentRun`, `WorkflowRun` |
| Output | `EngineResult` carrying `EngineResult` |
| Dependencies | OpenTelemetry collector, PostgreSQL |
| Models | none (deterministic) |

#### Operations

- `record_run`: Persist run metadata.
- `export_trace`: Send spans to OpenTelemetry.

#### Responsibilities

- Span creation
- Token and cost accounting
- Attribute allow-list
- Correlation id propagation

#### Not responsible for

- Audit log (platform)
- Storing prompts or outputs by default

#### Workflow

1. Start span
2. Filter attributes
3. Record usage
4. Export asynchronously

#### Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Exporter down | `DEPENDENCY_UNAVAILABLE` | - | Clinical workflow continues; drop is counted and reported. |

#### Ready when

- Attribute allow-list configured

#### Security

- Allow-list rather than block-list for attributes
- Langfuse only with content capture off

#### Safety

- Missing trace never upgrades a result

#### Metrics

- Trace coverage per run
- Content-leak test failures (must be zero)

#### Acceptance criteria

- Seeded synthetic identifiers never appear in exported spans
- Every run has a cost and duration
