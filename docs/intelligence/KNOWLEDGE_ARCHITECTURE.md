# Knowledge Architecture

Design for E07 and E08 (FR-0703). Status: connectors, terminology loaders and the update pipeline are written and tested against synthetic responses only. Every source is disabled and none has been called live. The register is [sources.yaml](../../knowledge/source-registry/sources.yaml).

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

## What exists

| Part | Where | Limits |
| --- | --- | --- |
| PubMed, PMC open access, Europe PMC connectors | [literature](../../intelligence/providers/literature) | Full text only from PMC, under one recognised Creative Commons licence; figures and tables are dropped |
| DailyMed, ClinicalTrials.gov, MedlinePlus connectors | same | Metadata and link only until terms are verified. MedlinePlus has no version, so a digest of the summary is stored |
| UCUM and LOINC lookup | [terminology.py](../../knowledge/pipelines/terminology.py) | Over files the operator supplies; no unit conversion |
| Refresh and retraction flags | [refresh.py](../../knowledge/pipelines/refresh.py) | The platform must schedule it, supply stored results and persist the flags |

A connector runs only if the register has `enabled: true`, `verification.status: VERIFIED` and no `blocked_by`. It may contact only the entry's `api_host`, over HTTPS, without redirects. Response shapes and rate limits are unverified against the live services.

ClinicalTrials.gov asks for the data processing date to be shown. `EvidenceSource` has no field for it, so this source must not be displayed until it does.

## Guideline sources

WHO and NICE ingestion is **refused**. There is no connector, and E08 stores no passage from either until the register records their terms as verified.

- NICE: AI use needs a licence the project does not hold.
- WHO: the licence recorded here is non-commercial and share-alike, and was read only as a search summary.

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
