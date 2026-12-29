# Explainability

Design for E21 (FR-0503). Status: NOT_STARTED.

| Output | Explanation offered | What it does not show |
| --- | --- | --- |
| Extracted value | Highlighted source region | Whether the report itself is right |
| Claim verdict | Passages with stance, and the verdict rule applied | Evidence that was not retrieved |
| Retrieval | Ranks, scores and exclusions | Clinical relevance |
| Imaging label | Gradient-based map such as Grad-CAM, if valid for the architecture | Lesion location, cause or correctness |
| Routing and safety | Rule id, policy version, inputs | — |
| Workflow | Steps, versions, cost, errors | The model's internal reasoning |

## Imaging maps

- Generated from the same model, weights and preprocessing as the prediction, for one named label.
- Stored as an `EXPLAINABILITY_MAP` artifact with method, target layer and label in provenance.
- Always shown with: "Shows image regions that influenced this model score. It does not outline disease."
- Off by default over the original image, with an opacity control and a colour-blind-safe scale.
- Not drawn when the prediction is unavailable, and never replaced with a decorative image.
- Before release, run sanity checks: randomized weights must change the map, and masking highlighted regions must change the score more than masking random regions.

## Language models

Text a model writes about its own reasoning is not evidence of how it reached a result. It is not stored as an explanation or shown as one. `VerificationResult.rationale` must refer to passages and is labelled as model-written.

Explanations have limitations too; failing to produce one yields `ENGINE_UNAVAILABLE` for E21 and does not hide the finding or its lack of explanation.
