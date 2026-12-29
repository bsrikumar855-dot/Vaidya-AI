# Evidence Graph

Design for E11 (FR-1001). Status: NOT_STARTED. Flow: [WF-13](../architecture/WORKFLOWS.md#wf-13-evidence-graph-construction). Storage: `graph_nodes` and `graph_edges` in PostgreSQL ([DATABASE_SCHEMA.md](../database/DATABASE_SCHEMA.md)).

The graph is a projection of authoritative tables. It adds navigation, not facts, and can be rebuilt at any time.

| Node | Row it points to |
| --- | --- |
| `artifact`, `observation`, `claim` | Same named tables |
| `evidence_source`, `evidence_chunk` | Knowledge tables |
| `verification`, `contradiction`, `review` | Result tables |

| Edge | From → to |
| --- | --- |
| `contains` | artifact → observation |
| `derived_from` | observation or claim → observation |
| `has_passage` | evidence source → chunk |
| `supports`, `contradicts` | chunk or observation → claim |
| `assessed_by` | claim → verification |
| `member_of` | observation, claim or chunk → contradiction |
| `reviewed_by` | claim or observation → review |

Rules:

- Every edge stores the run that created it and, for `supports` or `contradicts`, the citation id.
- Edges cannot cross workspaces; knowledge nodes are shared and read-only.
- Edges from invalid citations are removed; edges from unresolved contradictions are not.
- No edge weight is presented as strength of evidence.
- A claim without a path to an artifact or evidence source is displayed as unsupported.

API responses are bounded: start node, depth up to 3, 500 nodes by default, with the omitted count returned. These limits are starting values.

Neo4j will be reconsidered only if measured queries cannot meet NFR-01 with PostgreSQL recursive queries.

Evaluation: rebuild equality, referential integrity, workspace isolation tests and path completeness for every claim in a report.
