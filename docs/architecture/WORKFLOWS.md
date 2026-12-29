# Workflows

Target behaviour of the 20 product workflows. **None is implemented**; status is tracked in [IMPLEMENTATION_STATUS.md](../development/IMPLEMENTATION_STATUS.md).

Shared rules, not repeated below:

- Job states and transitions come from `packages/shared-contracts/state-machines/job-state.json`. `COMPLETED` is reachable only through `VERIFYING` and `AWAITING_REVIEW`, and does not mean clinically correct.
- Analysis workflows start with `202` and a `JobStatus`, need an authenticated member with write access to the case, and emit `analysis.requested`. Any non-terminal job can be cancelled.
- Payloads are contracts from [SHARED_CONTRACTS.md](../handoff/SHARED_CONTRACTS.md); error codes are in [ERROR_CODES.md](../api/ERROR_CODES.md); engines and agents are in the [engine](../intelligence/ENGINE_REGISTRY.md) and [agent](../intelligence/AGENT_REGISTRY.md) registries.
- Audit events carry identifiers only, never clinical content.

Canonical flow:

```mermaid
flowchart LR
  I[Input] --> V[Validation] --> P[Privacy processing] --> W[Workflow planning] --> S[Specialized intelligence] --> E[Evidence retrieval] --> F[Fusion] --> C[Candidate findings] --> IV[Independent verification] --> CD[Contradiction detection] --> G[Safety gate] --> H[Human review] --> R[Report]
```

| ID | Workflow | Requirements |
| --- | --- | --- |
| [WF-01](#wf-01-user-authentication-and-workspace-creation) | User authentication and workspace creation | FR-0101, FR-0102, SEC-01 |
| [WF-02](#wf-02-clinical-case-creation) | Clinical case creation | FR-0301, FR-0103, SEC-03 |
| [WF-03](#wf-03-artifact-upload-and-validation) | Artifact upload and validation | FR-0302, SEC-04, SAFE-02 |
| [WF-04](#wf-04-medical-document-processing) | Medical document processing | FR-0401, FR-0403, FR-0404 |
| [WF-05](#wf-05-ocr-and-clinical-entity-extraction) | OCR and clinical entity extraction | FR-0402, FR-0403, SAFE-03 |
| [WF-06](#wf-06-medical-image-inference) | Medical image inference | FR-0501, FR-0502, FR-0503, SAFE-01, SAFE-02, SAFE-11, SEC-11 |
| [WF-07](#wf-07-medical-literature-retrieval) | Medical literature retrieval | FR-0703, SEC-12 |
| [WF-08](#wf-08-hybrid-rag) | Hybrid RAG | FR-0701, SAFE-04 |
| [WF-09](#wf-09-clinical-claim-verification) | Clinical claim verification | FR-0601, FR-0602, FR-0603, SAFE-04, SAFE-05, SAFE-07 |
| [WF-10](#wf-10-multi-agent-orchestration) | Multi-agent orchestration | FR-1301, FR-1302, NFR-04, SAFE-10 |
| [WF-11](#wf-11-multimodal-evidence-fusion) | Multimodal evidence fusion | FR-0801, SAFE-06 |
| [WF-12](#wf-12-longitudinal-case-comparison) | Longitudinal case comparison | FR-0901 |
| [WF-13](#wf-13-evidence-graph-construction) | Evidence graph construction | FR-1001 |
| [WF-14](#wf-14-contradiction-detection) | Contradiction detection | FR-1002, SAFE-06 |
| [WF-15](#wf-15-independent-verification) | Independent verification | FR-0603, SAFE-05, SAFE-07 |
| [WF-16](#wf-16-safety-and-uncertainty-assessment) | Safety and uncertainty assessment | FR-1303, SAFE-01 to SAFE-12 |
| [WF-17](#wf-17-human-review) | Human review | FR-1201, SAFE-12 |
| [WF-18](#wf-18-report-generation) | Report generation | FR-1202, SAFE-05, SAFE-12 |
| [WF-19](#wf-19-ai-execution-monitoring) | AI execution monitoring | FR-1101, FR-1102, NFR-05 |
| [WF-20](#wf-20-failure-handling-and-recovery) | Failure handling and recovery | NFR-04, SAFE-10 |

## WF-01: User authentication and workspace creation

| | |
| --- | --- |
| Trigger | User opens `/login`, or finishes sign-in without a workspace. |
| Preconditions | OIDC provider reachable; client registered. |
| Inputs | Authorization code with PKCE; workspace name. |
| Engines | None |
| Agents | None |
| State transitions | Synchronous; no job. Session: anonymous → authenticated → expired or revoked. |
| Outputs | Session; workspace; `owner` membership. |
| Recovery | User retries sign-in. Existing sessions keep working until expiry when the provider is down. |
| Audit events | `auth.login_succeeded`, `auth.login_failed`, `auth.logout`, `workspace.created`, `workspace.member_added` |

**Steps**

1. The browser opens `/auth/login`; the backend redirects it to the provider with PKCE.
2. The provider returns to `/auth/callback`; the backend exchanges the code, validates issuer, audience, signature, nonce and expiry, and opens a server-side session.
3. Backend upserts `users` by issuer and subject.
4. A user without membership is sent to `/onboarding` and names a workspace.
5. Workspace and `owner` membership are written in one transaction.

```mermaid
sequenceDiagram
  actor U as User
  participant F as Frontend
  participant B as Backend
  participant I as OIDC provider
  participant D as PostgreSQL
  U->>F: Sign in
  F->>B: GET /auth/login
  B-->>F: Redirect with PKCE challenge
  F->>I: Authorization request
  I-->>F: Redirect to /auth/callback with code
  F->>B: GET /auth/callback
  B->>I: Exchange code
  I-->>B: Tokens
  B->>B: Validate tokens
  B->>D: Upsert user, write audit event
  B-->>F: Session
  opt No membership
    U->>F: Name workspace
    F->>B: Create workspace
    B->>D: Workspace and owner membership
  end
```

**Failure paths**

- Invalid token: `UNAUTHENTICATED`, no session.
- Provider down: `DEPENDENCY_UNAVAILABLE`; there is no local password fallback.
- Membership write fails: the workspace write rolls back.

**Acceptance criteria**

- A token with a wrong audience, issuer or expired time is refused.
- A second sign-in creates no second user.
- A new user sees no other workspace.

## WF-02: Clinical case creation

| | |
| --- | --- |
| Trigger | User submits the new-case form. |
| Preconditions | Authenticated member whose role allows writing. |
| Inputs | Title, `subject_pseudonym`, `data_classification`. |
| Engines | E02 (identifier check) |
| Agents | None |
| State transitions | Synchronous; no job. Case: `OPEN` → `CLOSED` → `ARCHIVED`. |
| Outputs | `ClinicalCase`. |
| Recovery | User corrects the input; on conflict the client reloads and reapplies. |
| Audit events | `case.created`, `case.updated`, `case.closed`, `case.archived`, `authz.denied` |

**Steps**

1. Authorize the role in the workspace.
2. Validate against `ClinicalCase`; reject text that matches direct-identifier patterns in the pseudonym.
3. Insert the case with `version` 1 and the audit event in one transaction.

```mermaid
flowchart LR
  A[Submit case] --> B{Role allowed?}
  B -- no --> X[FORBIDDEN and audit]
  B -- yes --> C{Valid and pseudonymous?}
  C -- no --> Y[VALIDATION_FAILED]
  C -- yes --> D[(Case and audit event)] --> E[Case page]
```

**Failure paths**

- Viewer role: `FORBIDDEN`.
- Suspected identifier: `VALIDATION_FAILED` naming the field, not the value.
- Stale `If-Match` on update: HTTP 412, `VALIDATION_FAILED`.

**Acceptance criteria**

- The case is invisible from another workspace.
- Concurrent updates cannot overwrite each other silently.

## WF-03: Artifact upload and validation

| | |
| --- | --- |
| Trigger | User uploads a file to a case. |
| Preconditions | Write access to an `OPEN` case; object storage ready. |
| Inputs | File bytes, declared classification. |
| Engines | E01, E02 |
| Agents | None |
| State transitions | Upload answers 201 with `validation_status: PENDING`. Artifact: `PENDING` → `ACCEPTED` or `REJECTED`. |
| Outputs | `Artifact`. |
| Recovery | A sweeper retries `PENDING` artifacts and deletes orphaned quarantine objects after the retention window. |
| Audit events | `artifact.uploaded`, `artifact.accepted`, `artifact.rejected`, `artifact.malware_detected` |

**Steps**

1. Enforce the size limit while streaming.
2. Store in the quarantine prefix and compute SHA-256.
3. E01 detects the media type from content and checks structure (PDF, DICOM, PNG, JPEG, CSV, JSON).
4. Scan for malware.
5. E02 checks DICOM tags and visible identifiers.
6. Move accepted files to the permanent prefix and set `ACCEPTED`; otherwise `REJECTED` with an error.

```mermaid
sequenceDiagram
  actor U as User
  participant B as Backend
  participant O as Object storage
  participant W as Worker (E01, E02)
  participant S as Malware scanner
  U->>B: Upload file
  B->>O: Stream to quarantine
  B-->>U: 201 Artifact PENDING
  B->>W: Validate artifact
  W->>O: Read bytes
  W->>S: Scan
  alt Clean, supported and suitable
    W->>O: Move to permanent prefix
    W->>B: ACCEPTED
  else Rejected
    W->>O: Delete or keep in quarantine by policy
    W->>B: REJECTED with error
  end
```

**Failure paths**

- Too large: `PAYLOAD_TOO_LARGE`.
- Type mismatch: `UNSUPPORTED_MEDIA_TYPE`.
- Malware: `MALWARE_DETECTED`, object deleted.
- Scanner down: the artifact stays `PENDING`; it is never accepted unscanned.

**Acceptance criteria**

- Renamed executables are rejected.
- No analysis can start on an artifact that is not `ACCEPTED`.
- The stored hash matches the bytes.

## WF-04: Medical document processing

| | |
| --- | --- |
| Trigger | `AnalysisRequest` of type `DOCUMENT`. |
| Preconditions | Artifact `ACCEPTED`; E03 ready. |
| Inputs | PDF or scanned report. |
| Engines | E01, E02, E03, E04, E05, E12, E22, E24 |
| Agents | A01, A02 |
| State transitions | `QUEUED` → `VALIDATING` → `PROCESSING` → `VERIFYING` → `AWAITING_REVIEW` → `COMPLETED`. |
| Outputs | `ClinicalObservation` and `ClinicalEntity` with `source_spans`. |
| Recovery | Per-page checkpoints; a retry processes only missing pages. |
| Audit events | `analysis.requested`, `document.parsed`, `analysis.awaiting_review`, `analysis.failed` |

**Steps**

1. Return 202 with a job id.
2. Classify pages as digital text or image.
3. Parse text, layout and tables with coordinates; send image pages to WF-05.
4. E04 and E05 produce entities and normalized measurements.
5. A02 lists items that need more evidence.
6. Check source spans, run the safety gate, wait for review.

```mermaid
flowchart TD
  A[Accepted PDF] --> B{Page has text layer?}
  B -- yes --> C[E03 parse layout and tables]
  B -- no --> D[WF-05 OCR]
  C --> E[E04 entities]
  D --> E
  E --> F[E05 normalize codes and units]
  F --> G[A02 flag gaps]
  G --> H[Check spans, E22 safety gate]
  H --> I[AWAITING_REVIEW]
  D -- no readable page --> J[ABSTAINED]
```

**Failure paths**

- Encrypted or corrupt PDF: `FAILED` with `VALIDATION_FAILED`.
- No readable page: `ABSTAINED` with `OCR_UNREADABLE`.
- Some pages unreadable: engine status `PARTIAL` and a limitation per page.

**Acceptance criteria**

- Every value links to a page region that contains it.
- Unreadable regions yield no number.

## WF-05: OCR and clinical entity extraction

| | |
| --- | --- |
| Trigger | Image page found in WF-04. |
| Preconditions | OCR model installed and its checksum verified. |
| Inputs | Page raster. |
| Engines | E03, E04, E05, E20 |
| Agents | A02 |
| State transitions | Runs inside `PROCESSING`. |
| Outputs | Text with boxes; `ClinicalEntity`; `ClinicalObservation` with `readability`. |
| Recovery | Reprocess single pages after a new scan is uploaded. |
| Audit events | `document.ocr_completed`, `document.region_unreadable` |

**Steps**

1. Deskew and measure resolution.
2. Recognize text with word boxes and recognizer scores.
3. Mark each region `READABLE`, `UNCERTAIN` or `UNREADABLE` using thresholds set by evaluation.
4. Extract entities with negation, uncertainty and temporality.
5. Parse value, unit and reference range; withhold values from unreadable regions.

```mermaid
flowchart TD
  A[Page image] --> B{OCR model ready?}
  B -- no --> X[MODEL_UNAVAILABLE]
  B -- yes --> C[Recognize words and boxes]
  C --> D{Region readability}
  D -- unreadable --> E[UNREADABLE, value null]
  D -- uncertain --> F[UNCERTAIN, review flag]
  D -- readable --> G[Entities and values]
  F --> G
  G --> H[Assertion: present, absent, possible, historical]
```

**Failure paths**

- OCR model missing: `MODEL_UNAVAILABLE`.
- Digits ambiguous: `UNCERTAIN` and highlighted for review.
- Entity model missing: text is returned with a limitation and no entities.

**Acceptance criteria**

- "No evidence of pneumonia" yields `ABSENT`.
- A blurred decimal point is never resolved by guessing.

## WF-06: Medical image inference

| | |
| --- | --- |
| Trigger | `AnalysisRequest` of type `IMAGE`. |
| Preconditions | Artifact `ACCEPTED`; an `AVAILABLE` manifest covers modality and task. |
| Inputs | DICOM or image. |
| Engines | E01, E06, E14, E20, E21, E22, E24 |
| Agents | A01, A03 |
| State transitions | `QUEUED` → `VALIDATING` → `PROCESSING` → `VERIFYING` → `AWAITING_REVIEW` → `COMPLETED`. |
| Outputs | `ModelRun`; imaging `ClinicalObservation`; `EXPLAINABILITY_MAP` artifact. |
| Recovery | Retry only `retryable` errors, such as a busy worker. A missing model needs an operator. |
| Audit events | `model.run_started`, `model.run_completed`, `model.run_rejected`, `model.checksum_mismatch` |

**Steps**

1. Verify modality, view and quality.
2. Select a manifest through E14; no substitute if none matches.
3. Model service verifies the checksum and loads the checkpoint.
4. Preprocess as the manifest states, run inference, validate output shape and range.
5. E21 creates explainability maps where the method is supported.
6. A03 describes the outputs within the model's label set.
7. Safety gate and review.

```mermaid
sequenceDiagram
  participant W as Worker
  participant R as E14 routing
  participant M as Model service (E06)
  participant X as E21
  participant G as E22 safety gate
  W->>W: Check modality and quality
  W->>R: Request task and modality
  alt No available manifest
    R-->>W: MODEL_UNAVAILABLE
    W->>W: Job FAILED
  else Manifest found
    W->>M: Artifact reference and model id
    M->>M: Verify checksum, preprocess, infer
    M-->>W: Validated output and ModelRun
    W->>X: Explainability request
    X-->>W: Map and limitations
    W->>G: Observations
    G-->>W: ALLOW_FOR_REVIEW, ABSTAIN or BLOCK
  end
```

**Failure paths**

- No manifest or checkpoint: `FAILED` with `MODEL_UNAVAILABLE`.
- CT submitted in V1: `FAILED` with `UNSUPPORTED_MODALITY`.
- NaN or wrong shape: `MODEL_OUTPUT_INVALID`.
- Checksum differs: `MODEL_CHECKSUM_MISMATCH`, model disabled.

**Acceptance criteria**

- With no checkpoint installed the user sees unavailable, never a prediction.
- Every observation names model, version and checksum.

## WF-07: Medical literature retrieval

| | |
| --- | --- |
| Trigger | Research question, claim check, or scheduled refresh. |
| Preconditions | At least one source `enabled` in the source registry. |
| Inputs | Query, or incremental update cursor. |
| Engines | E07, E08 |
| Agents | A04 |
| State transitions | Scheduled refresh has no user job; on demand it runs inside `PROCESSING`. |
| Outputs | `EvidenceSource`, `EvidenceChunk`. |
| Recovery | Resume from the stored cursor with backoff. |
| Audit events | `knowledge.source_queried`, `knowledge.source_ingested`, `knowledge.retraction_detected` |

**Steps**

1. Select permitted sources.
2. Query within the source's limits.
3. Record identifiers, licence, version, retraction status and `retrieved_at`.
4. Store permitted passages as chunks with hashes and queue embedding.

```mermaid
flowchart LR
  A[Query or cursor] --> B{Source enabled?}
  B -- no --> X[Refuse]
  B -- yes --> C[Connector with rate limit]
  C -- error --> Y[PROVIDER_ERROR]
  C --> D{Licence permits passage storage?}
  D -- no or unknown --> E[(Metadata only)]
  D -- yes --> F[Chunk, hash, de-duplicate]
  F --> G[(PostgreSQL)] --> H[(Qdrant index)]
```

**Failure paths**

- Source down: `PROVIDER_ERROR`; the result names the source that was not searched.
- Unknown licence: metadata only.
- Retracted: kept, flagged and excluded from support.

**Acceptance criteria**

- An outage is distinguishable from no results.
- A disabled source is never contacted.

## WF-08: Hybrid RAG

| | |
| --- | --- |
| Trigger | E09 `retrieve` request from A04 or A06. |
| Preconditions | PostgreSQL and Qdrant ready; an index exists for the embedding version. |
| Inputs | Question or atomic claim; filters. |
| Engines | E07, E09, E10, E12 |
| Agents | A04 |
| State transitions | Runs inside `PROCESSING` or `VERIFYING`. Empty retrieval leads to `ABSTAINED`. |
| Outputs | Ranked `EvidenceChunk` with `retrieval` ranks and scores. |
| Recovery | Rebuild the index from PostgreSQL. |
| Audit events | `retrieval.executed`, `retrieval.empty` |

**Steps**

1. Decompose the query and extract entities.
2. Expand with vocabulary synonyms, recorded in the trace.
3. Search dense and sparse indexes.
4. Fuse with reciprocal rank fusion.
5. Rerank with the cross-encoder (E10).
6. Apply evidence quality, retraction and relevance rules.
7. Return passages, or abstain when none remains.

```mermaid
flowchart TD
  Q[Question or claim] --> D[Decompose, entities, expansion]
  D --> V[Dense search in Qdrant]
  D --> S[Sparse search]
  V --> F[Reciprocal rank fusion]
  S --> F
  F --> R[E10 cross-encoder rerank]
  R --> G{Relevant, not retracted?}
  G -- none --> A[EVIDENCE_NOT_FOUND, abstain]
  G -- some --> O[Ranked chunks with provenance]
```

**Failure paths**

- Nothing relevant: `EVIDENCE_NOT_FOUND`, abstain.
- Qdrant down: `DEPENDENCY_UNAVAILABLE`; sparse-only results are allowed only when labelled as a limitation.
- Reranker missing: fused order with limitation `NOT_RERANKED`.

**Acceptance criteria**

- Every passage exists verbatim in PostgreSQL.
- The trace shows both ranks, the fused score and the rerank score.

## WF-09: Clinical claim verification

| | |
| --- | --- |
| Trigger | `AnalysisRequest` of type `CLAIM_VERIFICATION`. |
| Preconditions | Retrieval and a verifier are ready. |
| Inputs | Claim text. |
| Engines | E09, E10, E12, E15, E18, E19, E20, E22 |
| Agents | A01, A04, A06, A07 |
| State transitions | `QUEUED` → `VALIDATING` → `PROCESSING` → `VERIFYING` → `AWAITING_REVIEW` → `COMPLETED`; `ABSTAINED` when no claim has evidence. |
| Outputs | `ClinicalClaim`, `VerificationResult`, `Contradiction`. |
| Recovery | Each atomic claim is a checkpoint; retry only unfinished ones. |
| Audit events | `claim.submitted`, `claim.decomposed`, `claim.verified`, `claim.abstained` |

**Steps**

1. E15 decomposes the text into atomic claims and marks parts that cannot be checked.
2. WF-08 retrieves evidence for each claim, including a query for opposing evidence.
3. E12 checks that quotes are verbatim.
4. A06 (E19) assesses entailment per passage (WF-15).
5. A07 (E18) records conflict.
6. Safety gate and review.

```mermaid
sequenceDiagram
  participant A1 as A01 Supervisor
  participant E as E15 Reasoning
  participant A4 as A04 Research
  participant C as E12 Citations
  participant A6 as A06 Verification
  participant G as E22 Safety gate
  A1->>E: Decompose claim
  E-->>A1: Atomic claims
  loop Each claim
    A1->>A4: Supporting and opposing search
    A4-->>A1: Passages or none
    A1->>C: Check quotes
    A1->>A6: Assess entailment
    A6-->>A1: Verdict with citations
  end
  A1->>G: Claims and verdicts
  G-->>A1: Allow for review, abstain or block
```

**Failure paths**

- Question or opinion submitted: stays `UNVERIFIED` with limitation `NOT_CHECKABLE`.
- Verifier down: `VERIFIER_UNAVAILABLE`, status stays `UNVERIFIED`.
- Bad citation: the claim is rejected with `CITATION_INVALID` and its record kept (SAFE-05).

**Acceptance criteria**

- Conflicting evidence yields `CONFLICTING`, not a majority vote.
- No claim is `SUPPORTED` without a verifier run and a valid citation.

## WF-10: Multi-agent orchestration

| | |
| --- | --- |
| Trigger | A worker takes a queued job. |
| Preconditions | Capabilities known; request budget set. |
| Inputs | `AnalysisRequest`, capability snapshot. |
| Engines | E13, E14, E22, E24 |
| Agents | A01 to A08 as planned |
| State transitions | `QUEUED` → `VALIDATING` → `PROCESSING` → `VERIFYING` → `AWAITING_REVIEW`; `CANCELLED` on request. |
| Outputs | `WorkflowRun`, `WorkflowState`, `AgentRun`. |
| Recovery | Resume from the last checkpoint; steps use idempotency keys. |
| Audit events | `workflow.started`, `workflow.step_completed`, `workflow.budget_exceeded`, `agent.tool_denied`, `workflow.cancelled` |

**Steps**

1. A01 chooses a registered plan template; it cannot invent tools.
2. Check readiness of every step and mark unavailable ones.
3. Run steps in dependency order, in parallel where independent.
4. Checkpoint `WorkflowState` after each step.
5. Deduct cost, time and steps before each call.
6. Continue to verification, safety and review.

```mermaid
stateDiagram-v2
  [*] --> QUEUED
  QUEUED --> VALIDATING
  VALIDATING --> PROCESSING
  VALIDATING --> ABSTAINED
  PROCESSING --> VERIFYING
  PROCESSING --> ABSTAINED
  VERIFYING --> AWAITING_REVIEW
  VERIFYING --> ABSTAINED
  AWAITING_REVIEW --> COMPLETED
  QUEUED --> CANCELLED
  VALIDATING --> CANCELLED
  PROCESSING --> CANCELLED
  VERIFYING --> CANCELLED
  AWAITING_REVIEW --> CANCELLED
  QUEUED --> FAILED
  VALIDATING --> FAILED
  PROCESSING --> FAILED
  VERIFYING --> FAILED
  COMPLETED --> [*]
  ABSTAINED --> [*]
  CANCELLED --> [*]
  FAILED --> [*]
```

**Failure paths**

- Required step unavailable: `FAILED` with its error code.
- Optional step unavailable: `SKIPPED` with a limitation.
- Budget exhausted: `BUDGET_EXCEEDED`, stop.
- Agent requests a forbidden tool: refused and audited.

**Acceptance criteria**

- Killing a worker mid-run does not repeat completed steps.
- A cancelled job starts no further step.

## WF-11: Multimodal evidence fusion

| | |
| --- | --- |
| Trigger | `AnalysisRequest` of type `MULTIMODAL`. |
| Preconditions | Observations from at least two modalities in one case. |
| Inputs | Document and imaging observations; evidence passages. |
| Engines | E11, E15, E16, E18, E20 |
| Agents | A01, A05, A07 |
| State transitions | Linking in `PROCESSING`, checks in `VERIFYING`. |
| Outputs | Generated `ClinicalClaim`; graph edges. |
| Recovery | Recompute from stored observations; upstream inference is not repeated. |
| Audit events | `fusion.completed`, `finding.generated` |

**Steps**

1. Link observations that refer to the same concept, anatomy and time window.
2. Record the relation: agrees, conflicts, complements or unrelated.
3. A05 drafts candidate findings that cite observation ids.
4. Drop any finding without a source observation.
5. Continue with WF-14, WF-15 and WF-16.

```mermaid
flowchart TD
  D[Document observations] --> L[E16 link by concept, anatomy, time]
  I[Imaging observations] --> L
  L --> R{Relation}
  R -- agrees or complements --> C[A05 candidate finding]
  R -- conflicts --> X[E18 contradiction preserved]
  C --> S{Cites observations?}
  S -- no --> Z[Discard]
  S -- yes --> V[WF-15 verification]
  X --> V
```

**Failure paths**

- One modality only: stop with limitation `SINGLE_MODALITY`.
- Times unknown: link marked temporally unverified.
- Reasoning provider down: links are kept, no findings are generated.

**Acceptance criteria**

- Every finding lists its observations.
- Disagreement between report and image stays visible.

## WF-12: Longitudinal case comparison

| | |
| --- | --- |
| Trigger | `POST …/analyses/timeline` (`AnalysisRequest` type `TIMELINE`). |
| Preconditions | Two or more dated observations in a case. |
| Inputs | `ClinicalObservation` with `observed_at`, codes and units. |
| Engines | E05, E17, E18 |
| Agents | A01, A07 |
| State transitions | `PROCESSING` → `VERIFYING` → `AWAITING_REVIEW`; `ABSTAINED` when nothing is comparable. |
| Outputs | Timeline series; temporal `Contradiction`. |
| Recovery | Deterministic; safe to recompute. |
| Audit events | `timeline.computed` |

**Steps**

1. Group by code, or by reviewed label when no code exists.
2. Convert units with UCUM only within one dimension.
3. Order by observation time, not upload time.
4. Compute absolute and relative change.
5. List values that could not be compared and why.

```mermaid
flowchart LR
  A[Observations] --> B{Dated?}
  B -- no --> U[Undated list]
  B -- yes --> C{Same code and unit dimension?}
  C -- no --> N[Not comparable, with reason]
  C -- yes --> D[Convert units]
  D --> E[Order and compute change]
  E --> F[Timeline for review]
```

**Failure paths**

- Missing date: item listed as undated, excluded from trends.
- Incompatible units: not compared.
- Different methods or ranges: compared with a limitation.

**Acceptance criteria**

- mg/dL and mmol/L values are compared only with an analyte-specific conversion.
- No trend is described as improvement or deterioration without review.

## WF-13: Evidence graph construction

| | |
| --- | --- |
| Trigger | A workflow produces observations, claims or citations; or `POST …/analyses/graph` (type `EVIDENCE_GRAPH`). |
| Preconditions | Source rows exist in PostgreSQL. |
| Inputs | Artifacts, observations, claims, citations, contradictions. |
| Engines | E11, E12 |
| Agents | None; deterministic |
| State transitions | Runs at the end of `PROCESSING` and again after `VERIFYING`. |
| Outputs | `graph_nodes`, `graph_edges`. |
| Recovery | Rebuild the case graph from authoritative tables. |
| Audit events | `graph.updated` |

**Steps**

1. Upsert nodes keyed by contract id.
2. Add typed edges with provenance.
3. Check that no edge points outside the case workspace.
4. Return a bounded neighbourhood to the client.

```mermaid
flowchart LR
  AR[Artifact] -->|contains| OB[Observation]
  OB -->|supports| CL[Claim]
  SR[Evidence source] -->|has passage| CH[Chunk]
  CH -->|cited by| CL
  CL -->|assessed by| VR[Verification]
  CO[Contradiction] ---|member| CL
  CO ---|member| OB
```

**Failure paths**

- Missing endpoint: edge rejected and logged.
- Graph too large: truncated with an explicit count.

**Acceptance criteria**

- Every claim node reaches an artifact or evidence source, or is marked unsupported.
- A rebuild gives the same graph.

## WF-14: Contradiction detection

| | |
| --- | --- |
| Trigger | New observations, claims or evidence in a case. |
| Preconditions | Two or more comparable statements. |
| Inputs | Observation pairs, claim verdicts, passages. |
| Engines | E16, E17, E18, E19 |
| Agents | A07 |
| State transitions | Runs inside `VERIFYING`. |
| Outputs | `Contradiction` with `resolution: UNRESOLVED`. |
| Recovery | Re-run on the affected statements only. |
| Audit events | `contradiction.detected`, `contradiction.explained` |

**Steps**

1. E18 applies deterministic checks: opposite assertions, incompatible values at one time, impossible date order.
2. Compare report and imaging observations.
3. A07 examines candidate pairs in text and literature.
4. Store each conflict with all members, type and severity.
5. Pass unresolved conflicts to the safety gate and report.

```mermaid
flowchart TD
  A[New statements] --> B[E18 deterministic rules]
  A --> C[A07 semantic comparison]
  B --> D{Conflict?}
  C --> D
  D -- no --> E[Continue]
  D -- yes --> F[(Contradiction, UNRESOLVED)]
  F --> G[Shown in review, graph and report]
  G --> H[Reviewer may add explanation]
```

**Failure paths**

- A07 unavailable: deterministic checks still run, limitation `SEMANTIC_CHECK_UNAVAILABLE`.
- Uncertain pair: recorded as low severity, not dropped.

**Acceptance criteria**

- No code path deletes or auto-resolves a contradiction.
- Only a review record can set `EXPLAINED_BY_REVIEWER`.

## WF-15: Independent verification

| | |
| --- | --- |
| Trigger | Candidate claims reach `VERIFYING`. |
| Preconditions | A verifier that is not the generating run; preferably a different model. |
| Inputs | `ClinicalClaim`, cited chunks, observations. |
| Engines | E12, E14, E19, E20 |
| Agents | A06 |
| State transitions | Runs in `VERIFYING`. |
| Outputs | `VerificationResult`. |
| Recovery | Verification can be requested again later without regenerating the claim. |
| Audit events | `claim.verification_started`, `claim.verified`, `claim.verification_unavailable` |

**Steps**

1. Check that verifier and generator run ids differ.
2. Give the verifier the claim and evidence only, without the generator's reasoning.
3. Check citation text and stance.
4. Assess support and contradiction per passage.
5. Derive the verdict by fixed rules and store the result.

```mermaid
sequenceDiagram
  participant S as A01
  participant C as E12
  participant V as A06 with E19
  participant D as Verdict rules
  S->>S: verifier run differs from generator run
  S->>C: Check cited quotes
  C-->>S: VALID or INVALID
  S->>V: Claim and valid passages only
  alt Verifier ready
    V-->>D: Stance per passage
    D-->>S: SUPPORTED, REFUTED, CONFLICTING or INSUFFICIENT_EVIDENCE
  else Not ready
    V-->>S: VERIFIER_UNAVAILABLE
  end
```

**Failure paths**

- Verifier unavailable: `VERIFIER_UNAVAILABLE`, claim stays `UNVERIFIED`.
- Malformed output: `MODEL_OUTPUT_INVALID`, one retry, then unavailable.
- Same model for both roles: refused with `VERIFIER_UNAVAILABLE` ([ADR-0012](../decisions/ADR-0012-independent-verification.md)).

**Acceptance criteria**

- The generator cannot verify itself.
- `SUPPORTED` without a valid citation fails contract validation.

## WF-16: Safety and uncertainty assessment

| | |
| --- | --- |
| Trigger | Verification finished, or an engine abstained. |
| Preconditions | Safety policy version loaded. |
| Inputs | Claims, verdicts, contradictions, limitations, confidence. |
| Engines | E20, E22 |
| Agents | None; agents cannot change the outcome |
| State transitions | `VERIFYING` → `AWAITING_REVIEW`, `ABSTAINED` or `FAILED`, by the [job outcome table](../security/MEDICAL_SAFETY_POLICY.md#job-outcome). |
| Outputs | `SafetyDecision`. |
| Recovery | Fix the policy and re-evaluate stored inputs; earlier decisions are kept. |
| Audit events | `safety.evaluated`, `safety.abstained`, `safety.blocked` |

**Steps**

1. E20 keeps only confidence with a recorded method; otherwise null.
2. E22 evaluates SAFE-01 to SAFE-12 as code.
3. Return `ALLOW_FOR_REVIEW`, `ABSTAIN` or `BLOCK` with rule ids.
4. Apply the strictest outcome for each subject.

```mermaid
flowchart TD
  A[Verified output] --> B[E20 confidence check]
  B --> C{Policy loaded?}
  C -- no --> X[SAFETY_BLOCKED]
  C -- yes --> D[Evaluate SAFE rules]
  D -- block rule --> E[BLOCK]
  D -- abstain rule --> F[ABSTAIN]
  D -- none --> G[ALLOW_FOR_REVIEW]
  G --> H[WF-17 human review]
```

**Failure paths**

- Policy cannot load: `SAFETY_BLOCKED`; the gate fails closed.
- Rule raises an error: treated as `BLOCK`.

**Acceptance criteria**

- Same inputs and policy version give the same decision.
- No result reaches review without a decision.

## WF-17: Human review

| | |
| --- | --- |
| Trigger | Job enters `AWAITING_REVIEW`. |
| Preconditions | Reviewer has `clinician_reviewer` in the workspace. |
| Inputs | Findings, sources, contradictions, limitations. |
| Engines | E22, E24 |
| Agents | None |
| State transitions | `AWAITING_REVIEW` → `COMPLETED` or `CANCELLED`. Review: `UNREVIEWED` → `IN_REVIEW` → `APPROVED`, `REJECTED` or `CORRECTION_REQUESTED`. |
| Outputs | `ReviewRecord`. |
| Recovery | Drafts are kept; the reviewer reloads after a conflict. |
| Audit events | `review.opened`, `review.approved`, `review.rejected`, `review.correction_requested` |

**Steps**

1. Open the review with sources beside findings.
2. Approve, reject or request correction for each subject version.
3. Rejection and correction need a comment.
4. A correction creates a new version; the original remains.
5. The job completes when every required subject has a decision.

```mermaid
sequenceDiagram
  actor R as Clinician reviewer
  participant F as Frontend
  participant B as Backend
  participant D as PostgreSQL
  R->>F: Open review
  F->>B: Subject, sources, contradictions
  R->>F: Decision and comment
  F->>B: Decision with subject version
  B->>B: Role and version check
  alt Allowed
    B->>D: Append ReviewRecord and audit event
    B-->>F: Updated status
  else Refused
    B-->>F: FORBIDDEN or CONFLICT
  end
```

**Failure paths**

- Other role: `FORBIDDEN`.
- Subject changed since opening: `CONFLICT`.
- Fixture content: approval refused.

**Acceptance criteria**

- Records cannot be updated or deleted.
- `COMPLETED` with a rejection never displays as approved.

## WF-18: Report generation

| | |
| --- | --- |
| Trigger | `AnalysisRequest` of type `REPORT`. |
| Preconditions | Reviewed findings exist; unreviewed content is allowed only in a draft marked `UNREVIEWED`. |
| Inputs | Findings, citations, contradictions, limitations, reviews. |
| Engines | E12, E22 |
| Agents | A08 |
| State transitions | `PROCESSING` → `VERIFYING` → `AWAITING_REVIEW` → `COMPLETED`. |
| Outputs | `ClinicalReport`; `REPORT_EXPORT` artifacts. |
| Recovery | Render again from the stored contract. |
| Audit events | `report.generated`, `report.approved`, `report.exported`, `report.downloaded` |

**Steps**

1. E12 checks citations again.
2. A08 arranges existing findings; it adds no clinical statement.
3. Reject any sentence without a claim or observation id.
4. Render PDF and JSON from one `ClinicalReport`, always with disclaimer and review status.
5. Store as a new immutable version.

```mermaid
flowchart TD
  A[Reviewed findings] --> B[E12 citation check]
  B --> C[A08 arrange content]
  C --> D{Every statement traced?}
  D -- no --> X[Reject content]
  D -- yes --> E[ClinicalReport version N]
  E --> F[PDF and JSON]
  F --> G[AWAITING_REVIEW]
  G -- correction --> H[Version N+1]
  G -- approved --> I[Approved report]
```

**Failure paths**

- Citation no longer valid: section withheld.
- Rendering fails: `FAILED`, the previous version is untouched.
- A08 unavailable: a deterministic template is used and labelled.

**Acceptance criteria**

- PDF and JSON carry the same findings and version.
- A draft cannot be mistaken for an approved report.

## WF-19: AI execution monitoring

| | |
| --- | --- |
| Trigger | Any workflow, agent, engine or model run. |
| Preconditions | Telemetry configured; the platform works without the trace backend. |
| Inputs | Run records, spans, usage. |
| Engines | E24 |
| Agents | None |
| State transitions | Read-only. |
| Outputs | `JobEvent` stream; run tree; metrics. |
| Recovery | The client falls back to polling `GET /jobs/{job_id}`. |
| Audit events | `trace.viewed` |

**Steps**

1. Create the correlation id at the API and pass it to every component.
2. Write run records to PostgreSQL.
3. Publish `JobEvent` with an increasing `seq`; the backend streams it by SSE.
4. Export traces and metrics after removing clinical content.
5. Show the run tree in `/workflows`.

```mermaid
sequenceDiagram
  participant C as Client
  participant B as Backend
  participant W as Worker
  participant D as PostgreSQL
  participant T as Telemetry
  W->>D: Run records and job events
  W-)T: Redacted spans and metrics
  C->>B: Open SSE with Last-Event-ID
  B->>D: Events after seq
  B-->>C: JobEvent stream
  C->>B: Open run tree
  B->>D: Runs by correlation id
  B-->>C: Status, timing, cost, errors
```

**Failure paths**

- Trace backend down: PostgreSQL records remain; export is dropped and counted.
- Client disconnects: resume with `Last-Event-ID`.

**Acceptance criteria**

- One id finds logs, runs and events.
- A telemetry scan finds no clinical text.
- Cost shown equals the sum of recorded usage.

## WF-20: Failure handling and recovery

| | |
| --- | --- |
| Trigger | Error, timeout, cancellation or lost worker. |
| Preconditions | Job is not terminal. |
| Inputs | `EngineError`, last checkpoint. |
| Engines | E13, E22, E24 |
| Agents | A01 |
| State transitions | Any non-terminal state except `AWAITING_REVIEW` → `FAILED`; any non-terminal state → `CANCELLED`. Terminal jobs never restart; a retry by the user is a new job. |
| Outputs | Terminal `JobStatus` with errors. |
| Recovery | Operator inspects the dead-letter queue and submits a new job linked by correlation id. |
| Audit events | `job.failed`, `job.retried`, `job.cancelled`, `job.recovered` |

**Steps**

1. Classify by `retryable`.
2. Retry with backoff and jitter up to the step limit, within budget.
3. After the limit, fail a required step or skip an optional one with a limitation.
4. A sweeper finds jobs with a stale heartbeat, resumes from the checkpoint or marks them `FAILED`.
5. Tell the user what failed and what can be tried.

```mermaid
flowchart TD
  A[Step error] --> B{Retryable?}
  B -- yes --> C{Attempts and budget left?}
  C -- yes --> D[Backoff and retry step]
  C -- no --> E{Step required?}
  B -- no --> E
  E -- yes --> F[Job FAILED with error]
  E -- no --> G[SKIPPED with limitation]
  H[Stale heartbeat] --> I{Checkpoint usable?}
  I -- yes --> J[Resume]
  I -- no --> F
```

**Failure paths**

- `MODEL_UNAVAILABLE`, `UNSUPPORTED_MODALITY`, `CITATION_INVALID`: never retried automatically.
- Repeated crash: moved to the dead-letter queue.

**Acceptance criteria**

- No job stays non-terminal without a heartbeat beyond the limit, except while awaiting review.
- A retry never uses another model silently.
