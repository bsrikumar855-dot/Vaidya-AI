# Providers

Adapters that isolate engines from vendors. None exists yet.

| Directory | Interface to build | Candidates |
| --- | --- | --- |
| `llm/` | Structured generation returning validated output, `ModelReference` and `CostUsage` | Groq, Gemini, OpenAI |
| `embeddings/` | Batch embedding with a pinned model and dimension | Local MedCPT candidates |
| `literature/` | Search and fetch returning `EvidenceSource` | See [KNOWLEDGE_ARCHITECTURE.md](../../docs/intelligence/KNOWLEDGE_ARCHITECTURE.md) |
| `storage/` | Read an artifact by key and verify its hash | S3-compatible storage |

Rules: external providers are off unless `EngineRequest.allow_external_providers` is true; adapters never log content; a provider failure is `PROVIDER_ERROR` and never triggers a silent switch.
