# Context Index

Every major document, with a shortcut by task. Canonical data sources are listed in [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md).

## By task

| You are about to | Read |
| --- | --- |
| Build an engine | [ENGINE_CONTRACTS](../intelligence/ENGINE_CONTRACTS.md), [ENGINE_REGISTRY](../intelligence/ENGINE_REGISTRY.md), [ERROR_HANDLING](../architecture/ERROR_HANDLING.md) |
| Build a runtime agent | [AGENT_REGISTRY](../intelligence/AGENT_REGISTRY.md), [AGENT_ORCHESTRATION](../intelligence/AGENT_ORCHESTRATION.md), [PROMPT_INJECTION_DEFENSE](../security/PROMPT_INJECTION_DEFENSE.md) |
| Add or evaluate a model | [MODEL_REGISTRY](../intelligence/MODEL_REGISTRY.md), [MODEL_BENCHMARKING](../evaluation/MODEL_BENCHMARKING.md), [DATASET_REGISTRY](../evaluation/DATASET_REGISTRY.md) |
| Add a knowledge source | [KNOWLEDGE_ARCHITECTURE](../intelligence/KNOWLEDGE_ARCHITECTURE.md), [HYBRID_RAG](../intelligence/HYBRID_RAG.md) |
| Add an endpoint | [openapi.yaml](../api/openapi.yaml), [API_CONTRACTS](../api/API_CONTRACTS.md), [AUTHORIZATION_MATRIX](../security/AUTHORIZATION_MATRIX.md) |
| Change the database | [DATABASE_SCHEMA](../database/DATABASE_SCHEMA.md), [MIGRATION_STRATEGY](../database/MIGRATION_STRATEGY.md) |
| Build a screen | [PAGE_SPECIFICATIONS](../frontend/PAGE_SPECIFICATIONS.md), [DESIGN_SYSTEM](../frontend/DESIGN_SYSTEM.md), [ACCESSIBILITY](../frontend/ACCESSIBILITY.md) |
| Change a contract | [SHARED_CONTRACTS](../handoff/SHARED_CONTRACTS.md), [PARALLEL_DEVELOPMENT_STRATEGY](../development/PARALLEL_DEVELOPMENT_STRATEGY.md) |
| Touch a safety rule | [MEDICAL_SAFETY_POLICY](../security/MEDICAL_SAFETY_POLICY.md), [AI_SAFETY](../intelligence/AI_SAFETY.md), [SAFETY_EVALUATION](../evaluation/SAFETY_EVALUATION.md) |
| Deploy or change infrastructure | [DEPLOYMENT_ARCHITECTURE](../architecture/DEPLOYMENT_ARCHITECTURE.md), [SECURITY_POLICY](../security/SECURITY_POLICY.md) |
| Prepare a release | [RELEASE_QUALITY_GATES](../evaluation/RELEASE_QUALITY_GATES.md), [IMPLEMENTATION_STATUS](../development/IMPLEMENTATION_STATUS.md) |

## Root files

- [AGENTS.md](../../AGENTS.md): instructions for every contributor. [CLAUDE.md](../../CLAUDE.md): Claude-specific additions.
- [README.md](../../README.md), [CONTRIBUTING.md](../../CONTRIBUTING.md), [SECURITY.md](../../SECURITY.md), [CODEOWNERS](../../CODEOWNERS)

## Product

- [requirements.yaml](../product/requirements.yaml): canonical requirement texts
- [PHASE_0_MASTER_BRIEF](../product/source/PHASE_0_MASTER_BRIEF.md): original brief
- [PRD](../product/PRD.md): Scope, modules and principles
- [PRD backlog map](../development/PRD_BACKLOG_MAP.md): Master PRD v2.0 requirements mapped to repository tasks
- [PRODUCT_VISION](../product/PRODUCT_VISION.md): Intent and success signals
- [USER_PERSONAS](../product/USER_PERSONAS.md): Roles and their risks
- [USER_STORIES](../product/USER_STORIES.md): Stories mapped to requirements
- [FUNCTIONAL_REQUIREMENTS](../product/FUNCTIONAL_REQUIREMENTS.md): Interpretation per module
- [NON_FUNCTIONAL_REQUIREMENTS](../product/NON_FUNCTIONAL_REQUIREMENTS.md): Quality targets and how to measure them
- [ACCEPTANCE_CRITERIA](../product/ACCEPTANCE_CRITERIA.md): Module acceptance
- [RELEASE_SCOPE](../product/RELEASE_SCOPE.md): V1, V2, V3

## Architecture

- [SYSTEM_ARCHITECTURE](../architecture/SYSTEM_ARCHITECTURE.md): Layers and boundaries
- [TECH_STACK](../architecture/TECH_STACK.md): Versions, licences, deferred dependencies
- [REPOSITORY_STRUCTURE](../architecture/REPOSITORY_STRUCTURE.md): Where things live
- [COMPONENT_DIAGRAMS](../architecture/COMPONENT_DIAGRAMS.md): Component views
- [WORKFLOWS](../architecture/WORKFLOWS.md): WF-01 to WF-20
- [DEPLOYMENT_ARCHITECTURE](../architecture/DEPLOYMENT_ARCHITECTURE.md): Environments and networks
- [INTEGRATION_ARCHITECTURE](../architecture/INTEGRATION_ARCHITECTURE.md): How the divisions connect
- [DEPENDENCY_MAP](../architecture/DEPENDENCY_MAP.md): Allowed dependencies
- [ERROR_HANDLING](../architecture/ERROR_HANDLING.md): Failure behaviour

## Intelligence

- [AI_ARCHITECTURE](../intelligence/AI_ARCHITECTURE.md): Intelligence overview
- [ENGINE_REGISTRY](../intelligence/ENGINE_REGISTRY.md): E01 to E24 (generated)
- [ENGINE_CONTRACTS](../intelligence/ENGINE_CONTRACTS.md): Engine protocol and results
- [AGENT_REGISTRY](../intelligence/AGENT_REGISTRY.md): A01 to A08 (generated)
- [AGENT_ORCHESTRATION](../intelligence/AGENT_ORCHESTRATION.md): Planning, budgets, checkpoints
- [MODEL_REGISTRY](../intelligence/MODEL_REGISTRY.md): Models and manifest rules
- [MEDICAL_IMAGING](../intelligence/MEDICAL_IMAGING.md): E06
- [DOCUMENT_INTELLIGENCE](../intelligence/DOCUMENT_INTELLIGENCE.md): E01, E03
- [CLINICAL_NLP](../intelligence/CLINICAL_NLP.md): E04, E05
- [KNOWLEDGE_ARCHITECTURE](../intelligence/KNOWLEDGE_ARCHITECTURE.md): Sources and ingestion
- [HYBRID_RAG](../intelligence/HYBRID_RAG.md): E09, E10
- [CLAIM_VERIFICATION](../intelligence/CLAIM_VERIFICATION.md): E12, E19
- [MULTIMODAL_FUSION](../intelligence/MULTIMODAL_FUSION.md): E16
- [LONGITUDINAL_INTELLIGENCE](../intelligence/LONGITUDINAL_INTELLIGENCE.md): E17
- [EVIDENCE_GRAPH](../intelligence/EVIDENCE_GRAPH.md): E11
- [EXPLAINABILITY](../intelligence/EXPLAINABILITY.md): E21
- [UNCERTAINTY](../intelligence/UNCERTAINTY.md): E20
- [ANTI_HALLUCINATION](../intelligence/ANTI_HALLUCINATION.md): Controls against invented content
- [AI_SAFETY](../intelligence/AI_SAFETY.md): E22 and safety design

## API

- [API_CONTRACTS](../api/API_CONTRACTS.md): Conventions
- [openapi.yaml](../api/openapi.yaml): Interface, planned and implemented
- [ERROR_CODES](../api/ERROR_CODES.md): Codes and HTTP mapping
- [EVENT_CONTRACTS](../api/EVENT_CONTRACTS.md): Server-Sent Events

## Database

- [DATABASE_SCHEMA](../database/DATABASE_SCHEMA.md): Target tables
- [ENTITY_RELATIONSHIPS](../database/ENTITY_RELATIONSHIPS.md): ER diagrams
- [MIGRATION_STRATEGY](../database/MIGRATION_STRATEGY.md): Migrations
- [DATA_LIFECYCLE](../database/DATA_LIFECYCLE.md): Storage and deletion

## Frontend

- [UI_UX_SPECIFICATION](../frontend/UI_UX_SPECIFICATION.md): Experience principles
- [DESIGN_SYSTEM](../frontend/DESIGN_SYSTEM.md): Tokens and components
- [PAGE_SPECIFICATIONS](../frontend/PAGE_SPECIFICATIONS.md): All 18 routes
- [COMPONENT_REGISTRY](../frontend/COMPONENT_REGISTRY.md): Components
- [ANIMATION_SYSTEM](../frontend/ANIMATION_SYSTEM.md): Motion
- [ACCESSIBILITY](../frontend/ACCESSIBILITY.md): WCAG 2.2 AA approach
- [FRONTEND_ARCHITECTURE](../frontend/FRONTEND_ARCHITECTURE.md): Code structure and data flow

## Security

- [SECURITY_POLICY](../security/SECURITY_POLICY.md): Controls
- [THREAT_MODEL](../security/THREAT_MODEL.md): Threats
- [PRIVACY_POLICY](../security/PRIVACY_POLICY.md): Data handling
- [AUTHORIZATION_MATRIX](../security/AUTHORIZATION_MATRIX.md): Roles and permissions
- [PROMPT_INJECTION_DEFENSE](../security/PROMPT_INJECTION_DEFENSE.md): Untrusted text
- [MEDICAL_SAFETY_POLICY](../security/MEDICAL_SAFETY_POLICY.md): SAFE rules and enforcement
- [DATA_RETENTION](../security/DATA_RETENTION.md): Retention

## Evaluation

- [TESTING_STRATEGY](../evaluation/TESTING_STRATEGY.md): Test levels
- [AI_EVALUATION](../evaluation/AI_EVALUATION.md): Evaluation method
- [MODEL_BENCHMARKING](../evaluation/MODEL_BENCHMARKING.md): Model benchmarks
- [RAG_EVALUATION](../evaluation/RAG_EVALUATION.md): Retrieval metrics
- [SAFETY_EVALUATION](../evaluation/SAFETY_EVALUATION.md): Safety suites
- [RELEASE_QUALITY_GATES](../evaluation/RELEASE_QUALITY_GATES.md): Gates
- [DATASET_REGISTRY](../evaluation/DATASET_REGISTRY.md): Datasets

## Development

- [backlog.yaml](../development/backlog.yaml): canonical tasks
- [IMPLEMENTATION_PLAN](../development/IMPLEMENTATION_PLAN.md): Phases and gates
- [MASTER_BACKLOG](../development/MASTER_BACKLOG.md): Tasks (generated)
- [REQUIREMENTS_TRACEABILITY](../development/REQUIREMENTS_TRACEABILITY.md): Matrix and metrics (generated)
- [IMPLEMENTATION_STATUS](../development/IMPLEMENTATION_STATUS.md): What works, with evidence
- [OWNERSHIP_MATRIX](../development/OWNERSHIP_MATRIX.md): Who owns what
- [PARALLEL_DEVELOPMENT_STRATEGY](../development/PARALLEL_DEVELOPMENT_STRATEGY.md): Worktrees and contract changes
- [GIT_WORKFLOW](../development/GIT_WORKFLOW.md): Branches and commits
- [CODING_STANDARDS](../development/CODING_STANDARDS.md): Code rules
- [DEFINITION_OF_DONE](../development/DEFINITION_OF_DONE.md): Completion checklist
- [BLOCKERS](../development/BLOCKERS.md): Open blockers
- [INTEGRATION_LOG](../development/INTEGRATION_LOG.md): Cross-division record

## Handoff

- [PROJECT_CONTEXT](../handoff/PROJECT_CONTEXT.md): Decisions every session needs
- [CLAUDE_CODE_HANDOFF](../handoff/CLAUDE_CODE_HANDOFF.md): Intelligence division
- [CODEX_HANDOFF](../handoff/CODEX_HANDOFF.md): Platform division
- [SHARED_CONTRACTS](../handoff/SHARED_CONTRACTS.md): Using and changing contracts
- [SESSION_RESUME](../handoff/SESSION_RESUME.md): Where to continue
- [FOUNDATION_COMPLETION_REPORT](../handoff/FOUNDATION_COMPLETION_REPORT.md): Phase 0 result

## Decisions, audits, runbooks and model cards

- [docs/decisions](../decisions/): architecture decision records
- [INITIAL_REPOSITORY_AUDIT](../audits/INITIAL_REPOSITORY_AUDIT.md): state before Phase 0
- [docs/runbooks](../runbooks/) and [docs/model-cards](../model-cards/)
