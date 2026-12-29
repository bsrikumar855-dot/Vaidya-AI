# Evidence Graph

Design for E11 (FR-1001). Status: NOT_STARTED. Flow: [WF-13](../architecture/WORKFLOWS.md#wf-13-evidence-graph-construction). Storage: `graph_nodes` and `graph_edges` in PostgreSQL ([DATABASE_SCHEMA.md](../database/DATABASE_SCHEMA.md)).

The graph is a projection of authoritative tables. It adds navigation, not facts, and can be rebuilt at any time.

| Node | Row it points to |
| --- | --- |
| `ARTIFACT`, `OBSERVATION`, `CLAIM` | Same named tables |
| `EVIDENCE_SOURCE`, `EVIDENCE_CHUNK` | Knowledge tables |
| `VERIFICATION`, `CONTRADICTION`, `REVIEW` | Result tables |

| Edge | From → to |
| --- | --- |
| `CONTAINS` | artifact → observation |
| `DERIVED_FROM` | observation or claim → observation |
| `HAS_PASSAGE` | evidence source → chunk |
| `SUPPORTS`, `CONTRADICTS` | chunk or observation → claim |
| `ASSESSED_BY` | claim → verification |
| `MEMBER_OF` | observation, claim or chunk → contradiction |
| `REVIEWED_BY` | claim or observation → review |
| `PRECEDES` | observation → later comparable observation |

These names match `EvidenceGraph` in [openapi.yaml](../api/openapi.yaml), which is canonical.

Rules:

- Every edge stores the run that created it and, for `supports` or `contradicts`, the citation id.
- Edges cannot cross workspaces; knowledge nodes are shared and read-only.
- Edges from invalid citations are removed; edges from unresolved contradictions are not.
- No edge weight is presented as strength of evidence.
- A claim without a path to an artifact or evidence source is displayed as unsupported.

API responses are bounded: start node, depth up to 3, 500 nodes by default, with the omitted count returned. These limits are starting values.

Neo4j will be reconsidered only if measured queries cannot meet NFR-01 with PostgreSQL recursive queries.

Evaluation: rebuild equality, referential integrity, workspace isolation tests and path completeness for every claim in a report.
