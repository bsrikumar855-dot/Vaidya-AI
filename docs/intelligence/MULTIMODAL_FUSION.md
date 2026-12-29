# Multimodal Fusion

Design for E16 with E11 and E15 (FR-0801, FR-0802). Status: NOT_STARTED. Flow: [WF-11](../architecture/WORKFLOWS.md#wf-11-multimodal-evidence-fusion).

Fusion works on structured observations, not on raw embeddings. This late-fusion design keeps every source visible and lets each engine be evaluated alone.

## Linking

Two observations are linked when all of these are known and compatible:

| Key | Rule |
| --- | --- |
| Concept | Same code, or an entry in a reviewed label-to-concept map |
| Anatomy | Same or containing region, with laterality respected |
| Time | Within a window defined per concept; unknown time gives an unverified link |
| Case | Same case and workspace, always |

Relations: `agrees`, `conflicts`, `complements`, `unrelated`. Model imaging labels are mapped through a table checked by a person, because "opacity" in a model and "consolidation" in a report are not synonyms.

## Candidate findings

A05 receives linked observations and passages and returns `ClinicalClaim` with `origin: GENERATED` and `observation_ids`. Code discards claims that cite no observation, or cite ids that were not supplied. A finding that depends on one modality says so.

## Never

- Average scores from different modalities into one number.
- Let agreement raise confidence unless a calibration study supports it; a report may have been written from the same image.
- Hide a conflict because one source seems more reliable.

Evaluation: link precision and recall on synthetic paired cases, unsupported-finding rate, and preserved-conflict rate, which must be 100 % on the test set. V2 adds CT, MRI and segmentation through the same observation contract.
