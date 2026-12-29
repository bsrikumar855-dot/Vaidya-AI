# Integration Tests

Cross-component tests that need real services. Mark them `integration`. They skip, with the reason printed, when the service is not configured; a skip is not a pass ([testing strategy](../../docs/evaluation/TESTING_STRATEGY.md)).

Tests that involve only the backend belong in `backend/tests`. This directory is for two or more divisions together.

Planned first: migrations on an empty database; row-level security with the application role; job submission → worker → SSE events → explicit `NOT_IMPLEMENTED`; upload → quarantine → accepted; Qdrant index rebuilt from PostgreSQL.
