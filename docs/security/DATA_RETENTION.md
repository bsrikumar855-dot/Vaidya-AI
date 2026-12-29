# Data Retention

Implements SEC-10. **Status: PARTIAL.** Platform cases and uploads have scheduled sweeps, opt-in quarantine expiry, historical object-version deletion and offline replay against a newer authoritative PostgreSQL copy. Production activation and retention for other data classes remain pending. Proposed periods require owner approval before real use.

| Class | Store | Default period | Deletion |
| --- | --- | --- | --- |
| Accepted artifacts | Object storage, `artifacts` row | Life of the case | Object deleted; row keeps id, hash and tombstone |
| Quarantined or rejected uploads | Object storage, `artifacts` row | 7 days if enabled by the operator | Object deleted and filename cleared; identifier, hash and tombstone retained |
| Observations, claims, evidence links | PostgreSQL | Life of the case | Deleted with the case |
| Review records, report versions | PostgreSQL, object storage | Life of the workspace | Deleted only with the workspace |
| Audit events | PostgreSQL | 365 days | Partition drop by the retention role, itself audited |
| Workflow, agent and model runs | PostgreSQL | 180 days in detail, then status and versions | Scheduled reduction |
| Job events | Redis stream, PostgreSQL | 24 hours, 30 days | Expiry |
| Checkpoints | PostgreSQL | 7 days after a terminal state | Scheduled |
| Application logs and traces | Telemetry store | 30 days | Store policy |
| Knowledge passages | PostgreSQL, Qdrant | While the source licence allows | Delete on retraction policy or licence change; Qdrant rebuilt |
| Sessions | Identity provider, Redis | 8 hours idle | Expiry |
| Backups | Encrypted storage | 30 days | Rotation |

## Rules

1. Deletion runs PostgreSQL tombstone → objects → Qdrant points → verification, is idempotent, and is retried until each store confirms.
2. Deleted data may persist in backups until rotation. The interface must say so. A restore replays tombstones before the system opens.
3. Audit events hold ids only, so they survive case deletion without keeping clinical content.
4. A legal or incident hold suspends deletion for named cases; only an owner sets it, and it is audited.

Case and artifact erasure requests hide the selected resources immediately. Owners may add or release a hold while erasure is queued. The operator command rechecks the hold before touching storage. Active uploads and downloads can require a short retry before a request or hold takes effect. [Operator instructions](../database/DATA_LIFECYCLE.md#run-platform-erasure)
