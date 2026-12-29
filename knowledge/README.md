# knowledge

Medical knowledge acquisition: source register, connectors and ingestion for E07, E08 and E09.

| Directory | Purpose | Status |
| --- | --- | --- |
| [source-registry](source-registry/README.md) | The only list of sources a connector may contact | SCAFFOLDED (register written, terms not finally approved) |
| [connectors](connectors/README.md) | One client per source | NOT_STARTED |
| [ingestion](ingestion/README.md) | Normalize, chunk, hash, de-duplicate | NOT_STARTED |
| [pipelines](pipelines/README.md) | Scheduled refresh and index rebuild | NOT_STARTED |

Owner: Claude Code. Design: [KNOWLEDGE_ARCHITECTURE.md](../docs/intelligence/KNOWLEDGE_ARCHITECTURE.md). Output contracts: `EvidenceSource`, `EvidenceChunk`.

Nothing here fetches data today. No source content may be committed to this public repository.
