# Pipelines

Status: NOT_STARTED. Celery schedules owned by the intelligence division, run on platform workers.

- `refresh_source`: incremental update per source, following `update_strategy`.
- `recheck_retractions`: updates `EvidenceSource.retracted`; a new retraction flags every dependent claim for re-verification.
- `rebuild_index`: recreates a Qdrant collection from PostgreSQL under a new name, then switches the alias. Qdrant is never the source of truth.
