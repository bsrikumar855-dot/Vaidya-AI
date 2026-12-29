# AI Architecture

How the intelligence division turns inputs into reviewable findings. Component details: [engines](ENGINE_REGISTRY.md), [agents](AGENT_REGISTRY.md), [models](MODEL_REGISTRY.md). Nothing described here is implemented beyond interfaces and registries.

## Principles in design terms

| Principle | Consequence |
| --- | --- |
| Evidence before conclusions | E15 cannot emit a claim without an observation id or a verbatim quote |
| Specialized models before generic reasoning | Images are read only by registered models (E06); LLMs see structured output |
| Independent verification | E19 has its own run, retrieval, model and context |
| Explicit uncertainty | Confidence is null unless E20 has a calibration for the exact model version |
| Deterministic safety | E12 and E22 contain no model |
| Human oversight | The workflow can end only in review, abstention, cancellation or failure |

## Data flow

```mermaid
flowchart LR
  A[Artifact] --> E01[E01 Ingestion] --> E02[E02 Privacy]
  E02 --> E03[E03 Document] --> E04[E04 NLP] --> E05[E05 Normalization]
  E02 --> E06[E06 Imaging]
  Q[Question or claim] --> E09[E09 Hybrid RAG] --> E10[E10 Reranking]
  E07[E07 Research] --> E08[E08 Knowledge ingestion] --> E09
  E05 --> E16[E16 Fusion]
  E06 --> E16
  E05 --> E17[E17 Longitudinal]
  E16 --> E15[E15 Reasoning]
  E10 --> E15
  E15 --> E12[E12 Citation integrity] --> E19[E19 Verification]
  E19 --> E18[E18 Contradiction]
  E17 --> E18
  E18 --> E22{E22 Safety gate}
  E22 -->|allow for review| R[Human review]
  E22 -->|abstain or block| X[ABSTAINED or FAILED, see safety policy]
  E19 --> E11[E11 Evidence graph]
  E18 --> E11
```

E13 runs the flow, E14 selects models, E20 and E21 annotate model output, E23 evaluates offline and E24 records everything.

## Where code runs

| Runtime | Content | Reason |
| --- | --- | --- |
| Celery worker | `intelligence` package | Long-running, restartable |
| `model-service` | PyTorch inference, checkpoints | Heavy dependencies, GPU, no egress |
| API process | Registry and readiness lookups only | Requests must stay fast |

## Trust levels

1. Policy code and contracts: trusted.
2. Specialized model output: validated for shape and range, still a machine observation.
3. LLM output: untrusted until schema, citation and verification checks pass.
4. Documents and retrieved passages: untrusted data; can never cause a tool call.

## Model use

- Generator (A05) and verifier (A06) must resolve to different models. If only one model is configured, verification returns `VERIFIER_UNAVAILABLE` and claims stay `UNVERIFIED`. This is a deliberate cost: independence is weaker if two models share training data, and evaluation must measure that.
- External LLM providers receive content only when workspace policy, data class and `allow_external_providers` all agree.
- Everything except generation should run locally, so that the platform works without paid credentials (NFR-07).

## Open questions

- Which clinical NER and entailment models to use; both need a benchmark.
- Whether a local LLM is good enough for grounded generation on developer hardware.
- Licences of model weights and training data, listed in [BLOCKERS.md](../development/BLOCKERS.md).
