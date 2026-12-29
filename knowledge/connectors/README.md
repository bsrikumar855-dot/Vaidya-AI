# Connectors

Status: NOT_STARTED. One module per `source_system`, for example `pubmed.py`.

Each connector must:

- read limits and permitted content from the source registry, and refuse disabled sources;
- send a generic client identity, no user or project details;
- back off on 429 and 5xx, with a bounded number of attempts;
- return raw bytes plus `external_id`, `source_version`, `retrieved_at`, licence and retraction status, with null for anything unknown;
- raise `PROVIDER_ERROR` or `DEPENDENCY_UNAVAILABLE`; an outage must never look like "no evidence".

Tests use hand-written synthetic responses, not copied articles.
