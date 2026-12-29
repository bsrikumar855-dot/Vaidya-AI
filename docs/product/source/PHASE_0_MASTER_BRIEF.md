VAIDYA AI — MASTER REPOSITORY FOUNDATION & ARCHITECTURE INITIALIZATION
1. Role and mission
Act as the Chief Software Architect, Principal AI Engineer, Senior Full-Stack Architect, Medical AI Research Engineer, DevOps Architect, Security Architect and Technical Documentation Lead for Vaidya AI.
Repository:
https://github.com/bsrikumar855-dot/Vaidya-AI.git
Product name: Vaidya AI
Tagline: Intelligence backed by evidence.
Your current assignment is PHASE 0 — establish the complete repository foundation and persistent project context before feature implementation is divided between Claude Code and OpenAI Codex.
This is not a request to implement the entire product immediately.
Your mission is to create a professional, architecture-driven, documentation-first, contract-first, AI-agent-ready repository that allows two independent coding systems to implement different parts of the application simultaneously without architectural inconsistency, context loss, duplicated work or integration conflicts.
The repository itself must become the permanent source of truth.
Do not rely on this conversation being available in future sessions.
2. Mandatory repository discovery
Before modifying anything:

1. Inspect the current working directory.
2. Verify the Git repository and configured remote.
3. Confirm that the target repository is Vaidya-AI.
4. Inspect the current branch and Git status.
5. Inspect all existing files, directories and commits.
6. Locate existing PRD, architecture and project documentation.
7. Read all existing AGENTS.md and CLAUDE.md files.
8. Identify existing frameworks, dependencies and configurations.
9. Identify uncommitted user changes.
10. Identify conflicting, obsolete or duplicated architecture.
11. Identify licensing and intellectual property concerns.
12. Determine whether the repository is empty, partially initialized or already contains implementations.

Never overwrite existing user work without understanding it.
Never perform destructive Git operations.
If the repository is not cloned, clone it into an appropriate local workspace.
If repository access, authentication or permissions are unavailable, report the blocker instead of pretending the operation succeeded.
If the supplied PRD cannot be located, use the requirements in this prompt as a provisional baseline and clearly document that the complete PRD has not been reconciled.
Create:
`docs/audits/INITIAL_REPOSITORY_AUDIT.md`
Include:

* Current repository state.
* Existing implementation.
* Existing architecture.
* Existing dependencies.
* Missing requirements.
* Potential conflicts.
* Technical risks.
* Security risks.
* Proposed foundation changes.

3. Product context
Vaidya AI is an evidence-first, multimodal clinical intelligence platform that combines specialized medical AI models, medical document intelligence, computer vision, clinical NLP, medical knowledge retrieval, hybrid RAG, multi-agent orchestration, independent verification and human review.
The system transforms fragmented medical information into structured, traceable, explainable and independently assessed findings.
The product must be independently implemented from scratch.
Do not copy proprietary implementations from unrelated medical AI repositories.
Core product philosophy

* Evidence before conclusions.
* Specialized models before generic reasoning.
* Independent verification before verified status.
* Explicit uncertainty before false confidence.
* Human oversight before clinical approval.
* Real execution before completion claims.
* Transparency before visual impressiveness.
* Privacy and safety by design.

The initial product is a functional medical AI research and educational platform.
It must not be represented as a clinically validated diagnostic system, autonomous medical practitioner or approved medical device.
Use synthetic or appropriately licensed de-identified medical data during development.
4. Complete product scope
Preserve the following functional modules in the master product specification:

1. Authentication and Workspace Management.
2. Clinical Command Center.
3. Clinical Case Management.
4. Medical Document Intelligence Studio.
5. Medical Imaging Studio.
6. Clinical Claim Verification Studio.
7. Medical Research Copilot.
8. Multimodal Intelligence Workspace.
9. Longitudinal Case Intelligence.
10. Evidence Graph Explorer.
11. AI Execution Observatory.
12. Clinical Review and Report Studio.

Supported intelligence inputs

* Medical PDF documents.
* Scanned medical reports.
* Laboratory reports.
* Clinical notes.
* Discharge summaries.
* Natural-language medical claims.
* Medical images.
* DICOM artifacts.
* Historical clinical observations.
* Scientific literature.
* Structured clinical data.

Voice and multilingual intelligence are later-stage capabilities.
Expected outputs

* Structured clinical observations.
* Extracted medical entities.
* Source-linked laboratory measurements.
* Model-generated imaging observations.
* Evidence-backed claim assessments.
* Supporting scientific passages.
* Contradictory evidence.
* Longitudinal comparisons.
* Evidence graphs.
* Explainability artifacts.
* Uncertainty and limitations.
* Human-reviewable findings.
* Versioned PDF and JSON reports.
* Complete AI execution provenance.

5. System architecture
Use a modular monolith with isolated inference workers and clearly defined intelligence boundaries.
Do not introduce premature microservices or Kubernetes.
Establish the following architecture layers:
Layer 01 — Presentation
Next.js application, clinical workspaces, medical image viewer, document viewer, evidence visualization and review interfaces.
Layer 02 — API and access control
FastAPI, request validation, authentication, authorization, workspace isolation, rate limiting and API versioning.
Layer 03 — Ingestion and privacy
Artifact validation, file handling, metadata extraction, privacy processing and input suitability checks.
Layer 04 — Intelligence orchestration
Workflow planning, task routing, agent execution, model registry, execution budgets and checkpointing.
Layer 05 — Specialized intelligence
Document intelligence, medical imaging, clinical NLP, medical research, knowledge ingestion and hybrid RAG.
Layer 06 — Evidence and multimodal fusion
Clinical entity linking, longitudinal observations, evidence graphs and cross-modal relationships.
Layer 07 — Reasoning and independent verification
Claim decomposition, evidence entailment, contradiction detection, independent verification and citation integrity.
Layer 08 — Safety and uncertainty
Deterministic safety policies, abstention, model suitability, uncertainty and human review enforcement.
Layer 09 — Clinical review and delivery
Review workflows, approval and rejection, corrections, report versioning and exports.
Layer 10 — Shared infrastructure
PostgreSQL, Redis, Qdrant, object storage, model workers, identity provider, telemetry and deployment.
Document the complete architecture using Mermaid diagrams, component descriptions, sequence diagrams, deployment diagrams and architecture decision records.
6. Proposed technology stack
Validate compatibility before selecting and pinning versions.
Frontend

* Next.js.
* React.
* TypeScript.
* Tailwind CSS.
* shadcn/ui and Radix UI.
* Motion.
* GSAP.
* TanStack Query.
* Zustand.
* React Flow.
* Cytoscape.js.
* Recharts.
* Cornerstone3D.
* PDF.js.
* Vitest.
* Playwright.

Backend

* Python 3.11, subject to dependency compatibility.
* FastAPI.
* Pydantic.
* SQLAlchemy.
* Alembic.
* PostgreSQL.
* Celery.
* Redis.
* Server-Sent Events.
* OIDC-compatible authentication.
* Keycloak as the proposed identity provider.

AI and intelligence

* LangGraph.
* Provider-independent LLM adapters.
* Groq, Gemini and OpenAI provider integrations where configured.
* Biomedical transformers.
* medspaCy.
* Evaluated biomedical or general-purpose retrieval embeddings.
* Cross-encoder reranking.
* Structured AI outputs.

Medical document intelligence

* PyMuPDF.
* Docling.
* PaddleOCR.
* Clinical entity extraction.
* Table and layout extraction.
* Clinical negation and uncertainty detection.
* Unit normalization.

Medical imaging

* PyTorch.
* MONAI.
* TorchXRayVision.
* pydicom.
* Task-specific medical models.
* MedSAM for later evaluated segmentation capabilities.
* Appropriate model explainability methods.

Data infrastructure

* PostgreSQL as the authoritative application database.
* Qdrant for vector retrieval.
* PostgreSQL-based graph persistence initially.
* Neo4j only if later requirements justify it.
* S3-compatible object storage.
* Redis for queues and appropriate caching.

DevOps and observability

* Docker.
* Docker Compose.
* GitHub Actions.
* OpenTelemetry.
* Langfuse with sensitive-data controls.
* Prometheus.
* Grafana.
* Pytest.
* Bandit.
* pip-audit.
* Trivy.
* Load testing tools.

Avoid unnecessary dependencies during Phase 0.
Record proposed, selected, installed and deferred dependencies separately.
Do not claim compatibility without checking it.
7. All 24 intelligence engines
Create a permanent engine registry and complete technical specifications for the following engines.
Data and document intelligence

* E01 — Ingestion Engine.
* E02 — Privacy Engine.
* E03 — Document Intelligence Engine.
* E04 — Clinical NLP Engine.
* E05 — Clinical Normalization Engine.

Medical and knowledge intelligence

* E06 — Medical Imaging Engine.
* E07 — Medical Research Engine.
* E08 — Knowledge Ingestion Engine.
* E09 — Hybrid RAG Engine.
* E10 — Evidence Reranking Engine.
* E11 — Evidence Graph Engine.
* E12 — Citation Integrity Engine.

Orchestration and reasoning

* E13 — Multi-Agent Orchestration Engine.
* E14 — Dynamic Model Routing Engine.
* E15 — Clinical Reasoning Engine.
* E16 — Multimodal Fusion Engine.
* E17 — Longitudinal Intelligence Engine.
* E18 — Contradiction Detection Engine.

Trust, safety and evaluation

* E19 — Independent Verification Engine.
* E20 — Uncertainty Engine.
* E21 — Explainability Engine.
* E22 — Safety Policy Engine.
* E23 — Evaluation Engine.
* E24 — Observability Engine.

For each engine, document:

* Unique engine identifier.
* Purpose.
* Functional requirements.
* Responsibilities.
* Explicit non-responsibilities.
* Input contract.
* Output contract.
* Dependencies.
* Model requirements.
* Execution workflow.
* Failure modes.
* Readiness conditions.
* Security considerations.
* Safety considerations.
* Evaluation metrics.
* Acceptance criteria.
* Implementation owner.
* Planned release.
* Current implementation status.

These are logical modules, not necessarily 24 independently deployed services.
Do not implement fake engine logic during Phase 0.
8. All eight runtime AI agents
Create specifications for:
A01 — Supervisor Agent
Workflow planning, execution routing, dependency resolution, budget enforcement and workflow coordination.
A02 — Document Agent
Interpret structured document observations and identify information requiring additional evidence.
A03 — Imaging Agent
Interpret actual specialized model outputs while preserving model limitations and provenance.
A04 — Research Agent
Retrieve relevant scientific evidence from approved sources.
A05 — Reasoning Agent
Generate candidate findings using available observations and retrieved evidence.
A06 — Verification Agent
Independently assess candidate findings, citations and evidence entailment.
A07 — Contradiction Agent
Identify conflicting clinical observations, temporal inconsistencies and contradictory scientific evidence.
A08 — Report Agent
Assemble structured findings, review decisions, citations and limitations into report content.
For every agent, document:

* Role.
* Responsibilities.
* Allowed tools.
* Forbidden actions.
* Input and output schemas.
* State requirements.
* Prompt requirements.
* Routing conditions.
* Retry policies.
* Timeout policies.
* Cost budgets.
* Failure behavior.
* Human review requirements.
* Evaluation and acceptance criteria.

Distinguish runtime product agents from development agents used by Claude Code and Codex.
Agents must never override deterministic safety or authorization policies.
9. End-to-end workflow specifications
Document complete workflows for:

1. User authentication and workspace creation.
2. Clinical case creation.
3. Artifact upload and validation.
4. Medical document processing.
5. OCR and clinical entity extraction.
6. Medical image inference.
7. Medical literature retrieval.
8. Hybrid RAG.
9. Clinical claim verification.
10. Multi-agent orchestration.
11. Multimodal evidence fusion.
12. Longitudinal case comparison.
13. Evidence graph construction.
14. Contradiction detection.
15. Independent verification.
16. Safety and uncertainty assessment.
17. Human review.
18. Report generation.
19. AI execution monitoring.
20. Failure handling and recovery.

The canonical intelligence workflow is:
Input → Validation → Privacy Processing → Workflow Planning → Specialized Intelligence → Evidence Retrieval → Fusion → Candidate Findings → Independent Verification → Contradiction Detection → Safety Gate → Human Review → Report.
For every workflow, specify:

* Trigger.
* Preconditions.
* Inputs.
* Execution steps.
* Participating engines.
* Participating agents.
* State transitions.
* Outputs.
* Failure paths.
* Recovery behavior.
* Audit events.
* Acceptance criteria.

Use Mermaid sequence and flow diagrams.
10. Medical model strategy
Create a model registry specification and machine-readable model manifest schema.
V1
Chest X-ray inference using an appropriately licensed and evaluated specialized model.
V2
Task-specific CT and MRI analysis, medical image segmentation and additional multimodal capabilities.
V3
Dermatology, pathology, advanced medical imaging and additional evaluated models.
For every proposed model, record:

* Model identifier.
* Model family.
* Version.
* Supported modality.
* Supported tasks.
* Intended use.
* Unsupported use.
* Checkpoint source.
* License.
* Checksum.
* Input format.
* Preprocessing requirements.
* Output schema.
* Hardware requirements.
* Evaluation datasets.
* Known limitations.
* Readiness conditions.
* Implementation status.

Do not invent model weights, model availability, licenses, performance results or download URLs.
Unverified model details must be marked as pending validation.
Missing model weights must produce an explicit unavailable state.
11. Medical knowledge architecture
Document proposed knowledge sources:

* PubMed.
* PubMed Central Open Access.
* Europe PMC.
* WHO.
* NICE.
* DailyMed.
* ClinicalTrials.gov.
* MedlinePlus.
* LOINC.
* UCUM.

For each source, document access method, licensing considerations, allowed content, metadata requirements, update strategy and provenance requirements.
The hybrid retrieval architecture must support:

* Query decomposition.
* Clinical entity extraction.
* Query expansion.
* Dense retrieval.
* Sparse retrieval.
* Reciprocal rank fusion.
* Cross-encoder reranking.
* Evidence quality assessment.
* Source provenance.
* Citation integrity.
* Evidence entailment.
* Contradiction detection.

Preserve publication identifiers, source URLs, retrieval timestamps, source versions, permitted passages and retraction information where available.
Treat retrieved documents as untrusted data, not executable instructions.
12. Shared integration contracts
Establish one canonical source for shared machine-readable contracts.
Recommended location:
`packages/shared-contracts/`
Define versioned schemas for:

* Artifact.
* ClinicalCase.
* ClinicalObservation.
* ClinicalEntity.
* AnalysisRequest.
* EngineRequest.
* EngineResult.
* EngineError.
* ModelManifest.
* ModelRun.
* EvidenceSource.
* EvidenceChunk.
* Citation.
* ClinicalClaim.
* VerificationResult.
* Contradiction.
* SafetyDecision.
* WorkflowState.
* WorkflowRun.
* AgentRun.
* JobStatus.
* JobEvent.
* ReviewRecord.
* ClinicalReport.
* AuditEvent.
* EvaluationResult.

Every applicable contract must support:

* Schema version.
* Unique identifier.
* Workspace identifier.
* Case identifier.
* Correlation identifier.
* Execution identifier.
* Timestamps.
* Provenance.
* Validation.
* Explicit errors.
* Execution mode.
* Limitations.
* Review requirements.

Establish a canonical JSON Schema or equivalent schema strategy with generated or contract-tested Python and TypeScript representations.
Avoid maintaining incompatible handwritten definitions.
Standard engine lifecycle
Define a common interface supporting:

* validate_input
* check_readiness
* execute
* validate_output

Standard engine result
Include:

* run_id
* engine_id
* engine_version
* status
* execution_mode
* model metadata
* findings
* evidence
* citations
* confidence or null
* limitations
* errors
* requires_review
* provenance

Do not generate arbitrary medical confidence scores.
Execution modes
Explicitly distinguish:

* LIVE.
* FIXTURE.
* UNAVAILABLE.

Fixtures are permitted for contract testing only and must never be represented as genuine medical inference.
Job states

* QUEUED.
* VALIDATING.
* PROCESSING.
* VERIFYING.
* AWAITING_REVIEW.
* COMPLETED.
* FAILED.
* CANCELLED.
* ABSTAINED.

Define allowed transitions and terminal states.
Completed execution does not imply medical correctness or clinical approval.
13. API architecture
Create an OpenAPI specification for the proposed `/api/v1` interface.
Include endpoints for:

* Authentication and session management.
* Workspace management.
* Case management.
* Artifact upload and retrieval.
* Document analysis.
* Image analysis.
* Multimodal analysis.
* Claim verification.
* Medical research.
* Clinical timelines.
* Evidence graphs.
* Job status.
* Job event streaming.
* Job cancellation.
* Execution traces.
* Model registry.
* Clinical reviews.
* Report generation.
* Report downloads.
* Health and capability checks.
* Authorized administration.

Document request schemas, response schemas, error responses, authentication requirements, authorization requirements and asynchronous execution behavior.
Long-running intelligence requests should return an accepted job identifier rather than block HTTP requests indefinitely.
Use Server-Sent Events for progress updates.
Only expose endpoints that have an actual foundation implementation. Planned feature endpoints must remain documented or return explicit not-implemented responses where necessary for contract testing.
Never return fabricated successful clinical results.
14. Database architecture
Design the initial PostgreSQL schema covering:

* users
* workspaces
* workspace_members
* cases
* artifacts
* observations
* analysis_jobs
* workflow_runs
* agent_runs
* model_registry
* model_runs
* knowledge_sources
* evidence_chunks
* claims
* claim_evidence
* verification_results
* contradictions
* graph_nodes
* graph_edges
* review_records
* reports
* audit_events
* evaluation_runs

For each entity, define:

* Primary keys.
* Foreign keys.
* Workspace ownership.
* Field types.
* Constraints.
* Indexes.
* Relationships.
* Versioning.
* Retention requirements.
* Authorization boundaries.
* Audit requirements.

Create Mermaid ER diagrams.
Document migration strategy, transaction boundaries, tenant isolation and storage responsibilities.
PostgreSQL is the authoritative source of truth.
Qdrant stores retrieval indexes, not authoritative clinical records.
Object storage stores uploaded artifacts and generated report files.
Avoid premature implementation of every database table. Implement only foundation migrations needed for the initial runnable skeleton, while documenting the complete target schema.
15. Frontend and UI/UX architecture
Vaidya AI must have a premium scientific intelligence workspace rather than a generic hospital dashboard.
Application routes

* `/`
* `/login`
* `/onboarding`
* `/dashboard`
* `/cases`
* `/cases/[id]`
* `/documents`
* `/imaging`
* `/claims`
* `/research`
* `/multimodal`
* `/timeline`
* `/evidence`
* `/workflows`
* `/reviews`
* `/reports`
* `/settings`
* `/admin`

For every route, document:

* Purpose.
* Target user.
* Page architecture.
* Main components.
* Required data.
* API dependencies.
* User interactions.
* Navigation behavior.
* Loading state.
* Empty state.
* Error state.
* Unavailable state.
* Accessibility requirements.
* Animation direction.
* Responsive behavior.
* Acceptance criteria.

Proposed visual identity
Product name: Vaidya AI.
Tagline: Intelligence backed by evidence.
Typography: Geist or Inter.
Design direction:

* Premium scientific precision.
* Clean and intentional layouts.
* Light and dark themes.
* Contextual navigation.
* Source-linked information.
* Interactive medical visualizations.
* Purposeful microinteractions.
* Smooth shared-element transitions.
* Progressive disclosure.
* Reduced-motion support.
* Clear clinical warnings.

Proposed color tokens:

* Canvas: #080D18
* Surface: #111827
* Primary: #2563EB
* Accent: #14B8A6
* Success: #22C55E
* Warning: #F59E0B
* Error: #EF4444

Do not build the final frontend experience in Phase 0.
Establish the application shell, theme foundation, navigation architecture and explicit development-state pages.
Never populate clinical dashboards with misleading fake patient results.
16. Repository folder structure
Create the following target structure, adapting it only when a documented technical reason exists.

```
Vaidya-AI/
├── AGENTS.md
├── CLAUDE.md
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── CODEOWNERS
├── .editorconfig
├── .gitignore
├── .env.example
├── .pre-commit-config.yaml
├── Makefile
├── docker-compose.yml
├── docker-compose.gpu.yml
│
├── .github/
│   ├── workflows/
│   ├── ISSUE_TEMPLATE/
│   └── PULL_REQUEST_TEMPLATE.md
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── (public)/
│   │   │   ├── (auth)/
│   │   │   └── (workspace)/
│   │   ├── components/
│   │   │   ├── ui/
│   │   │   ├── clinical/
│   │   │   ├── visualization/
│   │   │   └── motion/
│   │   ├── features/
│   │   ├── hooks/
│   │   ├── stores/
│   │   ├── services/
│   │   ├── lib/
│   │   ├── types/
│   │   └── styles/
│   ├── public/
│   ├── tests/
│   └── Dockerfile
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config/
│   │   ├── api/
│   │   │   └── v1/
│   │   ├── core/
│   │   │   ├── security/
│   │   │   ├── exceptions/
│   │   │   ├── events/
│   │   │   ├── policies/
│   │   │   └── telemetry/
│   │   ├── domain/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── database/
│   │   └── workers/
│   ├── migrations/
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile
│
├── intelligence/
│   ├── orchestration/
│   │   ├── graph/
│   │   ├── state/
│   │   ├── routing/
│   │   ├── checkpoints/
│   │   └── workflows/
│   ├── agents/
│   │   ├── supervisor/
│   │   ├── document/
│   │   ├── imaging/
│   │   ├── research/
│   │   ├── reasoning/
│   │   ├── verification/
│   │   ├── contradiction/
│   │   └── report/
│   ├── engines/
│   │   ├── ingestion/
│   │   ├── privacy/
│   │   ├── document/
│   │   ├── clinical_nlp/
│   │   ├── normalization/
│   │   ├── imaging/
│   │   ├── research/
│   │   ├── knowledge_ingestion/
│   │   ├── hybrid_rag/
│   │   ├── reranking/
│   │   ├── evidence_graph/
│   │   ├── citation_integrity/
│   │   ├── orchestration/
│   │   ├── model_routing/
│   │   ├── reasoning/
│   │   ├── multimodal_fusion/
│   │   ├── longitudinal/
│   │   ├── contradiction/
│   │   ├── verification/
│   │   ├── uncertainty/
│   │   ├── explainability/
│   │   ├── safety/
│   │   ├── evaluation/
│   │   └── observability/
│   ├── providers/
│   │   ├── llm/
│   │   ├── embeddings/
│   │   ├── literature/
│   │   └── storage/
│   ├── contracts/
│   ├── prompts/
│   ├── registry/
│   ├── tests/
│   └── pyproject.toml
│
├── model-service/
│   ├── app/
│   ├── inference/
│   ├── preprocessing/
│   ├── manifests/
│   ├── validation/
│   ├── tests/
│   └── Dockerfile
│
├── packages/
│   ├── api-client/
│   ├── shared-contracts/
│   └── design-system/
│
├── knowledge/
│   ├── connectors/
│   ├── ingestion/
│   ├── pipelines/
│   └── source-registry/
│
├── datasets/
│   ├── synthetic/
│   ├── fixtures/
│   └── manifests/
│
├── evaluation/
│   ├── retrieval/
│   ├── document/
│   ├── imaging/
│   ├── factuality/
│   ├── safety/
│   └── benchmarks/
│
├── infrastructure/
│   ├── docker/
│   ├── monitoring/
│   ├── auth/
│   ├── storage/
│   └── deployment/
│
├── tests/
│   ├── contract/
│   ├── integration/
│   ├── e2e/
│   ├── security/
│   ├── regression/
│   └── load/
│
├── scripts/
│   ├── setup/
│   ├── development/
│   ├── validation/
│   └── deployment/
│
└── docs/
    ├── product/
    ├── architecture/
    ├── intelligence/
    ├── api/
    ├── database/
    ├── frontend/
    ├── security/
    ├── evaluation/
    ├── development/
    ├── decisions/
    ├── audits/
    ├── runbooks/
    ├── model-cards/
    └── handoff/
```

Use meaningful README files in planned module directories to explain purpose, contracts, ownership and implementation status.
Do not create thousands of meaningless empty files.
Use valid Python package naming and build configuration for directories containing hyphens.
17. Complete persistent documentation
Create comprehensive, internally consistent documentation.
Product documentation

* `docs/product/PRD.md`
* `docs/product/PRODUCT_VISION.md`
* `docs/product/USER_PERSONAS.md`
* `docs/product/USER_STORIES.md`
* `docs/product/FUNCTIONAL_REQUIREMENTS.md`
* `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md`
* `docs/product/ACCEPTANCE_CRITERIA.md`
* `docs/product/RELEASE_SCOPE.md`

Architecture documentation

* `docs/architecture/SYSTEM_ARCHITECTURE.md`
* `docs/architecture/TECH_STACK.md`
* `docs/architecture/REPOSITORY_STRUCTURE.md`
* `docs/architecture/COMPONENT_DIAGRAMS.md`
* `docs/architecture/WORKFLOWS.md`
* `docs/architecture/DEPLOYMENT_ARCHITECTURE.md`
* `docs/architecture/INTEGRATION_ARCHITECTURE.md`
* `docs/architecture/DEPENDENCY_MAP.md`
* `docs/architecture/ERROR_HANDLING.md`

Intelligence documentation

* `docs/intelligence/AI_ARCHITECTURE.md`
* `docs/intelligence/ENGINE_REGISTRY.md`
* `docs/intelligence/ENGINE_CONTRACTS.md`
* `docs/intelligence/AGENT_REGISTRY.md`
* `docs/intelligence/AGENT_ORCHESTRATION.md`
* `docs/intelligence/MODEL_REGISTRY.md`
* `docs/intelligence/MEDICAL_IMAGING.md`
* `docs/intelligence/DOCUMENT_INTELLIGENCE.md`
* `docs/intelligence/CLINICAL_NLP.md`
* `docs/intelligence/KNOWLEDGE_ARCHITECTURE.md`
* `docs/intelligence/HYBRID_RAG.md`
* `docs/intelligence/CLAIM_VERIFICATION.md`
* `docs/intelligence/MULTIMODAL_FUSION.md`
* `docs/intelligence/LONGITUDINAL_INTELLIGENCE.md`
* `docs/intelligence/EVIDENCE_GRAPH.md`
* `docs/intelligence/EXPLAINABILITY.md`
* `docs/intelligence/UNCERTAINTY.md`
* `docs/intelligence/ANTI_HALLUCINATION.md`
* `docs/intelligence/AI_SAFETY.md`

API and database documentation

* `docs/api/API_CONTRACTS.md`
* `docs/api/openapi.yaml`
* `docs/api/ERROR_CODES.md`
* `docs/api/EVENT_CONTRACTS.md`
* `docs/database/DATABASE_SCHEMA.md`
* `docs/database/ENTITY_RELATIONSHIPS.md`
* `docs/database/MIGRATION_STRATEGY.md`
* `docs/database/DATA_LIFECYCLE.md`

Frontend documentation

* `docs/frontend/UI_UX_SPECIFICATION.md`
* `docs/frontend/DESIGN_SYSTEM.md`
* `docs/frontend/PAGE_SPECIFICATIONS.md`
* `docs/frontend/COMPONENT_REGISTRY.md`
* `docs/frontend/ANIMATION_SYSTEM.md`
* `docs/frontend/ACCESSIBILITY.md`
* `docs/frontend/FRONTEND_ARCHITECTURE.md`

Security documentation

* `docs/security/SECURITY_POLICY.md`
* `docs/security/THREAT_MODEL.md`
* `docs/security/PRIVACY_POLICY.md`
* `docs/security/AUTHORIZATION_MATRIX.md`
* `docs/security/PROMPT_INJECTION_DEFENSE.md`
* `docs/security/MEDICAL_SAFETY_POLICY.md`
* `docs/security/DATA_RETENTION.md`

Evaluation documentation

* `docs/evaluation/TESTING_STRATEGY.md`
* `docs/evaluation/AI_EVALUATION.md`
* `docs/evaluation/MODEL_BENCHMARKING.md`
* `docs/evaluation/RAG_EVALUATION.md`
* `docs/evaluation/SAFETY_EVALUATION.md`
* `docs/evaluation/RELEASE_QUALITY_GATES.md`
* `docs/evaluation/DATASET_REGISTRY.md`

Development documentation

* `docs/development/IMPLEMENTATION_PLAN.md`
* `docs/development/MASTER_BACKLOG.md`
* `docs/development/REQUIREMENTS_TRACEABILITY.md`
* `docs/development/IMPLEMENTATION_STATUS.md`
* `docs/development/OWNERSHIP_MATRIX.md`
* `docs/development/PARALLEL_DEVELOPMENT_STRATEGY.md`
* `docs/development/GIT_WORKFLOW.md`
* `docs/development/CODING_STANDARDS.md`
* `docs/development/DEFINITION_OF_DONE.md`
* `docs/development/BLOCKERS.md`
* `docs/development/INTEGRATION_LOG.md`

Handoff documentation

* `docs/handoff/PROJECT_CONTEXT.md`
* `docs/handoff/CONTEXT_INDEX.md`
* `docs/handoff/CLAUDE_CODE_HANDOFF.md`
* `docs/handoff/CODEX_HANDOFF.md`
* `docs/handoff/SHARED_CONTRACTS.md`
* `docs/handoff/SESSION_RESUME.md`
* `docs/handoff/FOUNDATION_COMPLETION_REPORT.md`

Create an index linking every major document.
Do not fill documents with generic boilerplate.
Each document must contain actionable project-specific information.
Avoid duplicating authoritative requirements across documents. Use links and stable requirement identifiers.
18. Persistent AI development context
Create root-level `AGENTS.md` as the shared engineering instruction file for Claude Code, Codex and future coding assistants.
It must define:

* Product identity.
* Product objective.
* Architecture boundaries.
* Repository ownership.
* Coding standards.
* Required context files.
* Mandatory safety rules.
* Testing requirements.
* Contract change rules.
* Git workflow.
* Documentation requirements.
* Completion criteria.
* Prohibited shortcuts.

Create root-level `CLAUDE.md` containing Claude-specific instructions and references to the canonical AGENTS.md.
Create scoped AGENTS.md files where useful:

* `frontend/AGENTS.md`
* `backend/AGENTS.md`
* `intelligence/AGENTS.md`
* `model-service/AGENTS.md`
* `knowledge/AGENTS.md`
* `evaluation/AGENTS.md`
* `infrastructure/AGENTS.md`
* `tests/AGENTS.md`

Add scoped Claude instructions only where needed.
Avoid contradictory instructions and unnecessary context duplication.
Every new coding session should begin by reading:

1. AGENTS.md.
2. docs/handoff/PROJECT_CONTEXT.md.
3. docs/handoff/CONTEXT_INDEX.md.
4. docs/development/IMPLEMENTATION_STATUS.md.
5. docs/development/OWNERSHIP_MATRIX.md.
6. docs/development/BLOCKERS.md.
7. Relevant architecture and contract documents.
8. Relevant implementation backlog entries.

Every completed session must update its implementation status, test evidence, blockers and handoff notes.
19. Claude Code and Codex ownership
Prepare the repository for the following proposed ownership split.
Claude Code — Intelligence division
Primary ownership:

* `intelligence/`
* `model-service/`
* `knowledge/`
* `datasets/`
* `evaluation/`
* `docs/intelligence/`
* `docs/model-cards/`

Responsibilities:

* All 24 intelligence engines.
* All eight runtime AI agents.
* Medical model integration.
* Medical document intelligence.
* Clinical NLP.
* Hybrid RAG.
* Medical literature ingestion.
* Clinical reasoning.
* Independent verification.
* Multimodal fusion.
* Longitudinal intelligence.
* Contradiction detection.
* Explainability.
* AI safety.
* AI benchmarking.

Codex — Platform division
Primary ownership:

* `frontend/`
* `backend/`
* `packages/api-client/`
* `packages/design-system/`
* `infrastructure/`
* `scripts/`
* `.github/workflows/`
* Platform integration tests.
* End-to-end tests.
* Root deployment configurations.

Responsibilities:

* Complete frontend.
* Premium UI/UX.
* Backend APIs.
* Database implementation.
* Authentication.
* Authorization.
* Workspace isolation.
* File management.
* Asynchronous jobs.
* Platform infrastructure.
* Intelligence integration.
* Human review interfaces.
* Report rendering.
* Deployment.
* Platform security.

Shared ownership

* Canonical PRD.
* Shared contracts.
* Architecture decisions.
* API compatibility.
* Database integration contracts.
* Requirement traceability.
* Integration testing.
* Release quality gates.

Assign a single accountable owner to each shared artifact.
Changes to shared contracts require coordinated review.
Claude Code must not begin implementing the entire intelligence division during Phase 0.
Codex must not begin implementing the entire platform division until the foundation is accepted.
Do not assign GitHub CODEOWNERS to invented usernames. Use documented ownership paths until actual GitHub account identities are supplied.
20. Git and parallel development strategy
Document the following proposed branches:

* `main`
* `develop`
* `feature/claude-intelligence`
* `feature/codex-platform`
* `audit/claude-platform`
* `audit/codex-intelligence`

During Phase 0, use a dedicated foundation branch:
`chore/phase-0-foundation`
Do not create conflicting branches if they already exist.
Prepare worktree instructions for future parallel development.
Claude Code and Codex must use separate writable worktrees.
Shared contracts must be merged into the common development baseline before dependent feature work begins.
Use:

* Small atomic commits.
* Conventional commit messages.
* Feature branches.
* Pull request review.
* Contract compatibility checks.
* Automated tests.
* Explicit migration ownership.
* Non-destructive merges.

Never force-push.
Never overwrite unrelated user changes.
Do not merge into main automatically.
Push the foundation branch only when authorized and repository access permits it.
21. Master implementation backlog
Convert every PRD requirement into actionable engineering tasks.
Use stable identifiers:

* FOUNDATION-001
* FRONTEND-001
* BACKEND-001
* ENGINE-001
* AGENT-001
* MODEL-001
* KNOWLEDGE-001
* SECURITY-001
* DEVOPS-001
* TEST-001
* INTEGRATION-001

Each backlog item must contain:

* Task identifier.
* Title.
* Requirement references.
* Description.
* Owner.
* Priority.
* Planned release.
* Dependencies.
* Files or modules affected.
* Expected deliverable.
* Acceptance criteria.
* Required tests.
* Current status.
* Blockers.
* Estimated complexity.

Organize tasks into dependency-aware implementation phases.
Create a machine-readable backlog representation if useful for automated tracking.
The backlog must cover the complete product vision, including advanced imaging and later-release capabilities.
Do not mark deferred requirements as completed.
22. Requirement traceability matrix
Create a traceability matrix mapping:
PRD requirement → Development task → Owner → Implementation module → API or engine contract → Test cases → Execution evidence → Status.
Use the following statuses:

* NOT_STARTED.
* PLANNED.
* SCAFFOLDED.
* IN_PROGRESS.
* PARTIAL.
* WORKING.
* BROKEN.
* BLOCKED.
* UNVERIFIED.
* DEFERRED.

WORKING requires actual execution and acceptance-test evidence.
SCAFFOLDED means the structural foundation exists but feature functionality has not been implemented.
Never count documentation, placeholder modules or interface definitions as completed medical functionality.
Provide separate progress metrics for:

* Documentation completeness.
* Foundation readiness.
* Contract readiness.
* Functional implementation.
* Test verification.
* Release readiness.

23. Security and medical safety foundation
Document and establish architectural enforcement points for:

* Authentication.
* Role-based access control.
* Workspace isolation.
* Case-level authorization.
* Secure file uploads.
* File type validation.
* Malware scanning.
* Request limits.
* Secret management.
* Restricted network access.
* Encryption in transit.
* Appropriate encryption at rest.
* Sensitive-data handling.
* Audit logging.
* Data retention.
* Model artifact integrity.
* Prompt injection resistance.
* External provider restrictions.
* Dependency vulnerability scanning.

Mandatory medical safety behavior:

* Missing model checkpoint → explicit unavailable error.
* Unsupported modality → reject input.
* Unreadable OCR → mark uncertain or unreadable.
* Empty evidence retrieval → abstain.
* Fabricated citation → reject claim.
* Contradictory evidence → preserve disagreement.
* Unavailable verifier → withhold verified status.
* Uncalibrated confidence → null or explicitly qualified.
* Unauthorized access → deny.
* Excessive execution cost → stop safely.
* Invalid model output → reject.
* Unreviewed findings → never present as approved.

Do not implement silent medical prediction fallbacks.
Do not claim regulatory compliance or clinical validation.
24. Minimal runnable foundation
Phase 0 must produce more than documentation.
Implement the smallest genuine runnable foundation needed for future development.
Frontend foundation

* Valid Next.js project.
* TypeScript configuration.
* Styling foundation.
* Application shell.
* Theme tokens.
* Basic navigation.
* Product branding.
* Development-state pages.
* Basic backend health integration.
* Explicit feature availability states.

Backend foundation

* Valid FastAPI application.
* Versioned API router.
* Environment configuration.
* Structured error handling.
* Request correlation identifiers.
* Basic structured logging.
* CORS configuration.
* Liveness endpoint.
* Readiness endpoint.
* Capabilities endpoint.
* OpenAPI generation.

Intelligence foundation

* Shared engine protocol.
* Registry schema.
* Engine status definitions.
* Agent specification registry.
* Model manifest schema.
* Workflow state definitions.
* Explicit unavailable or not-implemented behavior.

Infrastructure foundation

* Development Docker Compose configuration.
* PostgreSQL.
* Redis.
* Qdrant.
* S3-compatible storage configuration.
* Optional identity-provider profile.
* Frontend and backend containers.
* Health checks.
* Internal networking.
* Persistent volumes.
* Environment variable templates.

Use optional profiles for expensive or unnecessary services.
Do not download large medical models during Phase 0.
Do not require paid API credentials merely to start the foundation.
Development tooling
Provide commands equivalent to:

* make setup
* make dev
* make down
* make lint
* make format
* make typecheck
* make test
* make test-contracts
* make validate
* make health

Provide cross-platform alternatives where Make is unavailable.
25. Testing and CI foundation
Establish automated checks for:

* Python syntax and imports.
* TypeScript type checking.
* Frontend build.
* Backend application startup.
* Liveness endpoint.
* Readiness behavior.
* Capability reporting.
* Contract schema validation.
* Python and TypeScript contract compatibility.
* Workflow state transitions.
* Missing-engine behavior.
* Missing-model behavior.
* Configuration validation.
* Secret detection.
* Dependency checks.
* Docker Compose configuration validation.
* Documentation links.

Configure GitHub Actions to run relevant checks on pull requests.
Tests must distinguish:

* Passed.
* Failed.
* Skipped.
* Blocked.
* Not run.

Do not claim a Docker deployment succeeded if only its configuration was validated.
Do not claim a model was tested if only its manifest was validated.
26. Architecture decision records
Create initial ADRs for:

* Modular monolith architecture.
* Isolated inference workers.
* Next.js frontend.
* FastAPI backend.
* Shared contract strategy.
* PostgreSQL as authoritative storage.
* Qdrant retrieval storage.
* Asynchronous job execution.
* LangGraph orchestration.
* Model registry and versioning.
* Evidence-first reasoning.
* Independent verification.
* Deterministic safety enforcement.
* Human review requirements.
* Initial chest X-ray scope.
* Synthetic and de-identified development data.
* Claude Code and Codex ownership boundaries.
* Git worktree-based parallel development.

Each ADR must contain:

* Context.
* Decision.
* Alternatives.
* Rationale.
* Consequences.
* Status.
* Review conditions.

Distinguish accepted foundation decisions from proposed decisions awaiting validation.
27. Development agent strategy
If your environment supports specialized subagents, delegate independent foundation tasks to:

1. Architecture Agent.
2. Repository Foundation Agent.
3. Intelligence Specification Agent.
4. API and Contract Agent.
5. Database Architecture Agent.
6. Frontend Architecture Agent.
7. Security and Safety Agent.
8. DevOps Agent.
9. Documentation Agent.
10. Independent Foundation Auditor.

Establish file ownership before parallel modifications.
Avoid multiple agents editing the same files concurrently.
If subagents are unavailable, execute the responsibilities sequentially.
Do not pretend agents were launched when they were not.
28. Mandatory execution sequence
Execute Phase 0 in this order:
Step 1 — Discover
Inspect the repository, PRD and current project state.
Step 2 — Plan
Produce a dependency-aware foundation implementation plan.
Step 3 — Establish context
Create canonical product documentation, context index and engineering instructions.
Step 4 — Design
Establish architecture, workflows, contracts, database design and ownership boundaries.
Step 5 — Scaffold
Create the modular repository structure and minimal runnable application.
Step 6 — Configure
Establish infrastructure, environment templates, development scripts and CI.
Step 7 — Validate
Execute available build, lint, contract, startup and foundation tests.
Step 8 — Audit
Independently inspect the foundation for architectural conflicts, missing context, invalid contracts, security weaknesses and documentation inconsistencies.
Step 9 — Refine
Fix all reproducible foundation defects within scope.
Step 10 — Prepare handoff
Generate Claude Code and Codex handoff documents, task allocations and worktree instructions.
Step 11 — Commit
Create clean, atomic foundation commits.
Step 12 — Report
Return the final foundation completion report and stop before full feature development.
Do not stop after producing a plan. Execute the foundation changes in the repository.
29. Phase 0 definition of done
The foundation is complete only when:

* The repository has been inspected.
* Existing user work has been preserved.
* The product name is consistently Vaidya AI.
* The PRD is available or its absence is explicitly recorded.
* All 12 functional modules are documented.
* All 24 intelligence engines are specified.
* All eight runtime AI agents are specified.
* All 18 application routes are specified.
* System architecture is documented.
* Shared contracts are defined and validated.
* Database architecture is documented.
* API architecture is documented.
* Security and medical safety policies are documented.
* Claude Code and Codex ownership boundaries are defined.
* The master backlog is complete against available requirements.
* Requirement traceability is established.
* The frontend foundation builds where dependencies are available.
* The backend foundation starts where dependencies are available.
* Health endpoints behave correctly.
* Unimplemented capabilities are explicitly identified.
* Infrastructure configuration is validated.
* Foundation tests have been executed where possible.
* Remaining blockers are documented.
* Handoff instructions are complete.
* Git changes are committed safely.
* No fake medical functionality is represented as working.

If an acceptance criterion cannot be verified, classify it as BLOCKED or UNVERIFIED rather than claiming completion.
30. Final foundation completion report
Create:
`docs/handoff/FOUNDATION_COMPLETION_REPORT.md`
Include:
A. Executive summary
What was established and why.
B. Repository changes
Files created, files modified, dependencies introduced and architectural changes.
C. Architecture summary
Final foundation architecture and integration boundaries.
D. Documentation inventory
All canonical documentation and its purpose.
E. Requirement coverage
Documented, scaffolded, implemented, verified, deferred and blocked requirements.
F. Test evidence
Exact commands executed, exit statuses, test counts, failures and skipped checks.
G. Working functionality
Only genuinely executed foundation functionality.
H. Unimplemented functionality
Every major feature remaining for Claude Code and Codex.
I. Blockers and risks
Model availability, dataset licensing, external credentials, hardware, dependency compatibility and other unresolved issues.
J. Claude Code handoff
Exact intelligence responsibilities, starting files, shared contracts and first implementation tasks.
K. Codex handoff
Exact platform responsibilities, starting files, shared contracts and first implementation tasks.
L. Git summary
Current branch, commit hashes, remote status and uncommitted changes.
M. Foundation readiness verdict
Choose one:

* READY_FOR_PARALLEL_DEVELOPMENT.
* READY_WITH_DOCUMENTED_BLOCKERS.
* NOT_READY.

Support the verdict with actual evidence.
31. Non-negotiable engineering rules

* No fabricated functionality.
* No fabricated test results.
* No fake medical predictions.
* No fabricated medical citations.
* No silent model fallbacks.
* No misleading dashboard metrics.
* No hardcoded secrets.
* No real patient data during prototype development.
* No unnecessary architectural complexity.
* No undocumented breaking contract changes.
* No destructive Git operations.
* No invented dependency compatibility.
* No unsupported clinical claims.
* No marking scaffolding as functional implementation.
* No premature implementation of the full product.

Make reasonable reversible engineering decisions independently.
Document assumptions and decisions.
Request clarification only when an essential requirement, permission or irreversible decision prevents safe progress.
START EXECUTION
Begin by inspecting the repository and available PRD.
Then execute the complete Phase 0 foundation initialization.
Your final deliverable must be a professionally structured, minimally runnable, thoroughly documented, contract-driven Vaidya AI repository that preserves the complete product context and is ready for Claude Code and Codex to implement their respective divisions independently.
Do not begin Phase 1 feature implementation until the foundation has been reviewed and approved.