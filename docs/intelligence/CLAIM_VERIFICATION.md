# Claim Verification

Design for E15 (decomposition), E12, E18 and E19 (FR-0601 to FR-0603). Status: NOT_STARTED. Flows: [WF-09](../architecture/WORKFLOWS.md#wf-09-clinical-claim-verification), [WF-15](../architecture/WORKFLOWS.md#wf-15-independent-verification).

## Decomposition

"Drug A lowers blood pressure and is safe in pregnancy" becomes two claims. Each keeps population, dose, comparison and time when stated. Missing context is noted as a limitation, never filled in. Questions, opinions and advice about a specific person are not checkable and stay `UNVERIFIED`.

## Verdict rules

The verifier labels each valid passage `SUPPORTS`, `CONTRADICTS` or `NEUTRAL`. Code, not a model, derives the verdict:

| Valid supporting | Valid contradicting | Verdict |
| --- | --- | --- |
| ≥ 1 | 0 | `SUPPORTED` |
| 0 | ≥ 1 | `REFUTED` |
| ≥ 1 | ≥ 1 | `CONFLICTING` |
| 0 | 0 | `INSUFFICIENT_EVIDENCE` |
| Verifier not available | — | `VERIFIER_UNAVAILABLE`; claim stays `UNVERIFIED` |

There is no majority vote. Retracted sources count on neither side. The strength of evidence (study type, date, population match) is shown beside the verdict and does not change it silently. A single weak study that supports a claim therefore reads "supported by 1 observational study", not "true".

## What independent means

1. Verifier run id differs from generator run id.
2. The verifier sees the claim and passages, not the generator's reasoning or proposed verdict.
3. A different model is preferred. If the same model is used, add `SAME_MODEL_VERIFIER`.
4. The verifier may search again; it may not edit the claim.

Shared training data can still make two models wrong together. Independence lowers risk; human review remains mandatory.

## Citation integrity (E12)

A citation is `VALID` only if the chunk exists, its hash matches, `quoted_text` occurs in it after whitespace normalization only, and the source is permitted. Otherwise it is `INVALID` and removed; a claim left without citations returns to verification or is rejected with `CITATION_INVALID`. Identifiers produced by a model are never looked up and "repaired".

Evaluation: verdict macro-F1, false-`SUPPORTED` rate (the release gate), citation validity, abstention quality and adversarial claims with altered numbers or negation.
