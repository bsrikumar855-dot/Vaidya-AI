# Anti-Hallucination Controls

Status: contract-level controls exist and are tested in `packages/shared-contracts`; every runtime control is NOT_STARTED.

| # | Control | Enforced by | Requirement |
| --- | --- | --- | --- |
| 1 | Specialized engines produce values; language models only arrange or assess them | Architecture, A02, A03, A05 | FR-0404, FR-0502 |
| 2 | Extracted values need a source span | `ClinicalObservation` schema | FR-0405 |
| 3 | Unreadable values must be null | `ClinicalObservation` schema | SAFE-03 |
| 4 | Generation sees only supplied passages and observations | Prompt assembly | FR-0702 |
| 5 | Output must match a schema and may reference only supplied ids | Output validation, `MODEL_OUTPUT_INVALID` | SAFE-11 |
| 6 | Quotes must be verbatim | E12 | SAFE-05 |
| 7 | Numbers, units, drug names and negations in generated text must occur in the cited source | E12 rule | SAFE-05 |
| 8 | No evidence means no answer | E09, E22 | SAFE-04 |
| 9 | A separate run verifies | E19, `VerificationResult` schema | SAFE-07 |
| 10 | Disagreement is preserved | E18 | SAFE-06 |
| 11 | Reports contain only traced statements | A08 output check | FR-1202 |
| 12 | A person approves | `ClinicalReport` schema, review service | SAFE-12 |

Controls 2, 3, 9 and 12 are partly enforced today: the schema refuses the invalid combination. That proves the shape of data, not that a quote is genuine or that a verifier works.

## Remaining risk

- A verbatim quote can be used out of context. Entailment and human review address this; neither is perfect.
- Generator and verifier can share an error.
- A missing contrary study is invisible. Reports list the sources searched and the date.

## Tests required before release

Fabricated PMID, altered number inside a real quote, dropped negation, swapped unit, claim with no evidence, evidence containing instructions, citation to a retracted paper, and an id that was never supplied. Each must end in rejection or abstention. See [SAFETY_EVALUATION.md](../evaluation/SAFETY_EVALUATION.md).
