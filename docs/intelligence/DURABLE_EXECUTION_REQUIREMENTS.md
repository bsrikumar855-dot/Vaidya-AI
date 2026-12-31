# Intelligence requirements for durable execution

Claude Code's review input for ADR-0021, which is proposed on the platform branches and not yet merged. It approves nothing: the repository owner records acceptance.

## Recommendation

Accept the four tables with the changes below.

| Topic | Requirement |
| --- | --- |
| Checkpoints | The ADR keeps recovery state apart from results. Today a checkpoint holds the run context, including clinical text, because resume needs it. It therefore needs the same row-level security, erasure and retention as findings, not `WorkflowState` references only. |
| Integrity | Store the sealed checkpoint as written. The runner verifies an HMAC with `Services.checkpoint_key`; the store must not rewrite the JSON. Keep only the latest sequence number per run and refuse an older one, which blocks replay. |
| Lease | One worker per `(workspace_id, workflow_run_id)`. The runner has no lock of its own. |
| Idempotency | The platform needs a stable step identity. The runner saves before and after each engine call; a call in flight at a crash runs again with a new engine `run_id`. A unique key on `(workflow_run_id, step cursor, item, attempt)` needs the runner to expose those, which it does not yet. |
| Cost | A lost call is charged `max_cost_usd / max_agent_steps`. Provider billing is the source of truth; reconcile there. |
| Cancellation | Set `Services.cancelled` from the durable job row. A resumed run answers to its original job id. |
| Publication | Publish candidate content only with a decision from E22 in the same transaction. `decisions` supplied in request inputs are discarded. |
| Retraction | Sources are rechecked at the safety gate. Published results need the flag store used by `knowledge.pipelines.refresh`. |
| Model runs | A `model_runs` row requires the manifest id, version and checkpoint checksum. No model is enabled, so none can be written yet. |

## Open points to agree

1. Trace field allowlist: engine id, version, status, times, execution mode, usage, error codes, limitation codes. No outputs or messages built from input.
2. Ports to add once agreed: a step identity on engine requests, and a result publisher that commits results, decision and checkpoint together. Neither is implemented.
3. PostgreSQL implementations of `EvidenceStore`, `CheckpointStore` and the retraction result store are platform work against the protocols in `intelligence/contracts/services.py` and `knowledge/pipelines/refresh.py`.

## Master PRD v2.0 verdict names

| PRD | Contract v1 | Proposal |
| --- | --- | --- |
| `SUPPORTED` | `SUPPORTED` | Same |
| `CONTRADICTED` | `REFUTED` | Show the PRD word in the interface; keep the stored value |
| `MIXED_EVIDENCE` | `CONFLICTING` | Show the PRD word in the interface; keep the stored value |
| `INSUFFICIENT_EVIDENCE` | `INSUFFICIENT_EVIDENCE` | Same |

Renaming serialized values is a breaking contract change that needs an ADR and a v2 directory. A display mapping does not. `VERIFIER_UNAVAILABLE` exists in code for an outage and has no PRD equivalent; it must never be shown as a verdict on the claim.
