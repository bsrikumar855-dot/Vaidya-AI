# Deployment Architecture

## Development (Phase 0)

Docker Compose on one machine, no GPU and no paid credentials (NFR-07). Service definitions are in `docker-compose.yml`; optional profiles hold the identity provider and other heavy services.

```mermaid
flowchart LR
  subgraph host["Developer machine"]
    subgraph edge["edge network"]
      FE[frontend]
      BE[backend]
    end
    subgraph internal["internal network"]
      PG[(postgres)]
      RD[(redis)]
      QD[(qdrant)]
      S3[(seaweedfs)]
      MS["model-service (inference profile, optional GPU override)"]
      KC["keycloak (optional profile)"]
    end
  end
  FE --> BE
  BE --> PG
  BE --> RD
  BE --> QD
  BE --> S3
```

The compose file is authoritative for names, ports and health checks. Development credentials are throwaway values and must be refused outside development.

## Target V1

```mermaid
flowchart TB
  NET[Internet] --> LB["TLS reverse proxy"]
  LB --> FE["frontend replicas"]
  LB --> API["API replicas"]
  subgraph private["Private network, egress denied by default"]
    API --> RD[(Redis)]
    RD --> CPU["worker: default queue"]
    RD --> GPUW["worker: inference queue"]
    GPUW --> MS["model-service, GPU, no egress"]
    CPU --> PG[(PostgreSQL, encrypted)]
    CPU --> QD[(Qdrant)]
    CPU --> OBJ[(Object storage, encrypted)]
    CPU --> EGR["Egress proxy with allowlist"]
  end
  EGR --> P["Literature and LLM providers"]
```

| Role | Scales on | State |
| --- | --- | --- |
| frontend | Requests | None |
| API | Requests and open SSE streams | None |
| worker | Queue depth, per queue | None; checkpoints in PostgreSQL |
| model-service | Inference concurrency; one model set per GPU | Read-only weights |

Hosting provider and production topology are **not decided**. Kubernetes is excluded until a single-host or managed-container deployment is shown to be insufficient ([ADR-0001](../decisions/ADR-0001-modular-monolith.md)).

## Release order

1. Back up PostgreSQL.
2. Run migrations as a one-off job; they must be compatible with the previous application version ([MIGRATION_STRATEGY.md](../database/MIGRATION_STRATEGY.md)).
3. Roll model-service, workers, API, then frontend, so consumers never precede producers.
4. Gate traffic on `/api/v1/health/ready`; liveness only restarts a process.
5. Roll back application images first. Migrations roll forward.

Production requirements still open: TLS termination, secret manager, backups with a tested restore, encryption at rest (SEC-06, SEC-08). None is configured in Phase 0.
