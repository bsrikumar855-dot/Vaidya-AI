# knowledge

Medical knowledge acquisition: source register, connectors and ingestion for E07, E08 and E09.

| Directory | Purpose | Status |
| --- | --- | --- |
| [source-registry](source-registry/README.md) | The only list of sources a connector may contact | PARTIAL (register written and enforced; no terms verified) |
| [connectors](connectors/README.md) | One client per source | Code in [intelligence/providers/literature](../intelligence/providers/literature) |
| [ingestion](ingestion/README.md) | Normalize, chunk, hash, de-duplicate | Code in E08 |
| [pipelines](pipelines/README.md) | Terminology lookup, refresh and retraction flags | PARTIAL (not scheduled or wired to the platform) |

Owner: Claude Code. Design: [KNOWLEDGE_ARCHITECTURE.md](../docs/intelligence/KNOWLEDGE_ARCHITECTURE.md). Output contracts: `EvidenceSource`, `EvidenceChunk`.

Nothing fetches data today: every source is disabled. No source content may be committed to this public repository.
