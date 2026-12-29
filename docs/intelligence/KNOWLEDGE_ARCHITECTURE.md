# Knowledge Architecture

Design for E07 and E08 (FR-0703). Status: NOT_STARTED; no connector exists and every source is disabled. The register is [sources.yaml](../../knowledge/source-registry/sources.yaml).

## Sources at a glance

| Source | Used for | Main constraint | Terms checked |
| --- | --- | --- | --- |
| PubMed | Discovery, abstracts | Abstract copyright | Pending |
| PMC Open Access | Full text | Licence per article; FTP and OA Web Service retired in 2026, use the cloud service | Official summary |
| Europe PMC | Fallback discovery | Limits and retraction data unconfirmed | Secondary |
| WHO | Guidelines | CC BY-NC-SA 3.0 IGO: non-commercial | Official summary |
| NICE | Guidelines | **AI use needs a paid or approved licence**; no scraping or training | Official summary |
| DailyMed | Drug labels | Terms unconfirmed | Pending |
| ClinicalTrials.gov | Trial records | Attribution and processing date must be shown | Official summary |
| MedlinePlus | Plain-language topics | Third-party encyclopedia and monographs excluded | Pending |
| LOINC | Laboratory codes | Notice; table not committed | Secondary |
| UCUM | Units | Notice | Secondary |

"Official summary" means the publisher's page was read through a search summary, not directly. Terms must be read in full before a source is enabled.

Recommended start: PubMed and the PMC commercial-use group, because their identifiers and per-article licences are clearest.

## Storage

```mermaid
flowchart LR
  S[Approved source] --> C[Connector]
  C --> L{Licence gate}
  L -- metadata only --> P[(PostgreSQL: knowledge_sources)]
  L -- passages permitted --> K[Chunk and hash] --> P
  K --> Q[(evidence_chunks)] --> E[Embedding] --> V[(Qdrant index)]
```

PostgreSQL holds the authoritative passages. Qdrant stores vectors plus chunk ids and filter fields and can be rebuilt. Knowledge is shared by all workspaces, unlike clinical data; user documents never enter this index.

## Provenance and versioning

- Required: `external_id`, `url`, `source_version`, `retrieved_at`, `content_sha256`, licence, retraction status.
- Changed content creates a new source version. Old chunks stay while a claim cites them.
- `retracted` is null when unknown. Null is shown as "retraction status unknown".
- A new retraction flags dependent claims for verification again and raises `knowledge.retraction_detected`.

## Trust

Retrieved text is data. It is delimited in prompts, cannot call tools and cannot change policy (SEC-12). Active content is stripped at ingestion. Being published does not make a passage correct: quality tier and study type travel with it.
