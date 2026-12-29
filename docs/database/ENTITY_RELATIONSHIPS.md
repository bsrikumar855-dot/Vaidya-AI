# Entity Relationships

Column details and constraints are in [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md). `workspace_id` belongs to every tenant table and is drawn only where it is the main relationship.

## Foundation (implemented in migration 0001)

```mermaid
erDiagram
    users ||--o{ workspaces : creates
    users ||--o{ workspace_members : "belongs through"
    workspaces ||--o{ workspace_members : has
    workspaces |o--o{ audit_events : scopes
    users {
        uuid id PK
        varchar oidc_issuer UK
        varchar oidc_subject UK
        varchar status
    }
    workspaces {
        uuid id PK
        varchar name
        varchar status
        boolean allow_external_providers
        uuid created_by FK
        integer version
    }
    workspace_members {
        uuid workspace_id PK, FK
        uuid user_id PK, FK
        varchar_array roles
        varchar status
    }
    audit_events {
        uuid id PK
        uuid workspace_id FK
        uuid case_id
        uuid correlation_id
        text action
        varchar outcome
        jsonb metadata
    }
```

## Case data and execution (PLANNED)

```mermaid
erDiagram
    workspaces ||--o{ cases : owns
    cases ||--o{ artifacts : contains
    cases ||--o{ observations : contains
    cases ||--o{ analysis_jobs : "is analysed by"
    analysis_jobs ||--o{ workflow_runs : executes
    workflow_runs ||--o{ agent_runs : invokes
    workflow_runs |o--o{ model_runs : invokes
    model_registry |o--o{ model_runs : describes
    model_runs |o--o{ observations : produces
    observations |o--o| observations : supersedes
```

Observations point to artifacts through `source_spans`, a JSON contract field rather than a foreign key.

## Evidence and verification (PLANNED)

```mermaid
erDiagram
    knowledge_sources ||--o{ evidence_chunks : "is split into"
    cases ||--o{ claims : contains
    claims |o--o{ claims : "decomposes into"
    claims ||--o{ claim_evidence : cites
    evidence_chunks ||--o{ claim_evidence : "is quoted by"
    claims ||--o{ verification_results : "is assessed by"
    verification_results |o--o{ claim_evidence : relies_on
    cases ||--o{ contradictions : preserves
    cases ||--o{ graph_nodes : projects
    graph_nodes ||--o{ graph_edges : source
    graph_nodes ||--o{ graph_edges : target
```

`knowledge_sources` and `evidence_chunks` are shared by all workspaces and hold only published literature.

## Review, delivery and evaluation (PLANNED)

```mermaid
erDiagram
    workspace_members ||--o{ review_records : submits
    cases ||--o{ reports : has
    reports |o--o| reports : supersedes
    review_records |o--o{ reports : decides
    review_records |o--o{ contradictions : explains
    evaluation_runs {
        uuid id PK
        text subject_id
        text dataset_id
        jsonb metrics
    }
```

`evaluation_runs` is deliberately unconnected: it refers to engines, agents and models by their stable identifiers and never to workspace data.
