# Privacy Design

Engineering policy for development and prototype use. It is not a legal privacy notice; one is needed, with legal review, before outside users are admitted.

## Data rules

1. Real identifiable patient data is prohibited in every environment, including tests, screenshots, issues and logs.
2. Allowed classes are `SYNTHETIC` and `DEIDENTIFIED` under a licence recorded in the [dataset registry](../evaluation/DATASET_REGISTRY.md).
3. An `UNCLASSIFIED` artifact may be stored in quarantine, but not analysed externally or attached to a report.
4. The uploader declares the class. E02 checks it and can only make it stricter.

## E02 Privacy Engine requirements

| Input | Processing | When uncertain |
| --- | --- | --- |
| Text and PDF | Detect names, contacts, ids, dates, addresses and embedded metadata | Hold as `UNCLASSIFIED`, ask the uploader |
| DICOM | Remove or replace identifying tags using a pinned profile, drop private tags, remap UIDs consistently within a case | Reject |
| Image pixels | Detect burned-in text | Hold; never claim the image is clean |

Originals with suspected identifiers are not kept as usable artifacts: they stay in quarantine until the uploader deletes or replaces them, at most 7 days. Detection findings record type and location, never the detected value.

## External providers

A call leaves the platform only if all are true: workspace policy enables that provider, the data class is permitted, the provider's retention and training terms are recorded in the registry, and the content is the minimum needed. The default is off. A refusal is explicit and never reroutes to another provider.

| Data class | External LLM | Literature APIs |
| --- | --- | --- |
| `SYNTHETIC` | If workspace policy allows | Query terms only |
| `DEIDENTIFIED` | If policy, dataset licence and provider terms all allow | Query terms only, no case text |
| `UNCLASSIFIED` | Never | Never |

## Telemetry

Logs, traces and Langfuse receive ids, versions, timings, token counts and codes. Prompt and completion capture is off; it may be enabled only for `SYNTHETIC` data in development.

Retention and deletion: [DATA_RETENTION.md](DATA_RETENTION.md).
