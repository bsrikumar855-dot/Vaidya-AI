# Ingestion

Status: NOT_STARTED. Implements E08 between a connector and the stores.

Steps: parse → licence check → strip active content → section-aware chunking → `text_sha256` → de-duplicate by DOI, PMID, PMCID → write `EvidenceSource` and `EvidenceChunk` to PostgreSQL → queue embedding.

A document whose licence is unknown is stored as metadata only. Chunk offsets refer to the stored normalized text so that citations can be checked verbatim (E12).
