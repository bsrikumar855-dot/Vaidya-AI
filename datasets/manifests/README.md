# Dataset manifests

One YAML file per dataset. [candidates.yaml](candidates.yaml) lists datasets under consideration; none is approved or downloaded.

| Field | Meaning |
| --- | --- |
| `dataset_id` | Stable id, used by `EvaluationResult.dataset_id` |
| `kind` | `SYNTHETIC`, `DEIDENTIFIED` or `PUBLIC_BENCHMARK` |
| `source_url` | Official page |
| `version` | Exact release, or null |
| `licence`, `licence_status` | Terms; status is `PENDING`, `OFFICIAL_SUMMARY`, `SECONDARY` or `CONFIRMED` |
| `access` | `OPEN`, `REGISTRATION`, `CREDENTIALED` or `GENERATED` |
| `permitted_uses`, `prohibited_uses` | As written in the terms |
| `phi_risk` | Known re-identification or burned-in text risk |
| `checksum_sha256` | Of the exact archive, null until downloaded |
| `split_policy` | How leakage is prevented, normally patient level |
| `intended_evaluations` | Engines or models it can test |
| `approved_by`, `approved_on` | Repository owner's decision, null until given |

A dataset may be used only when `licence_status` is `CONFIRMED`, a checksum is recorded and approval is filled in.
