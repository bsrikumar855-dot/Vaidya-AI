# Release Scope

The `release` field in [requirements.yaml](requirements.yaml) is authoritative. Phases and tasks: [MASTER_BACKLOG.md](../development/MASTER_BACKLOG.md).

| Release | Contains | Does not contain |
| --- | --- | --- |
| Phase 0 | Documents, contracts, registries, runnable skeleton, infrastructure, CI | Any medical function, sign-in or case management |
| V1 | All 12 modules; documents, claims, literature and chest X-rays; reviewed reports | CT, MRI, segmentation, voice, other languages |
| V2 | CT and MRI for specific tasks (FR-0505), segmentation (FR-0506), extended fusion (FR-0802), imaging comparison (FR-0902) | General "any scan" analysis |
| V3 | Dermatology, pathology and other imaging (FR-0507), voice (FR-1304), languages (FR-1305) | — |

## Order inside V1

Platform core (P1) → documents and knowledge ingestion (P2) → imaging, retrieval and verification (P3) → orchestration, fusion, review and reports (P4) → hardening (P5).

The document slice comes first because it needs no GPU or paid provider and exercises the whole evidence chain.

## Rules

- A capability ships only with a passed evaluation (NFR-06). If chest X-ray evaluation cannot be completed because of licences or data, V1 may ship with imaging `UNAVAILABLE`; the owner decides.
- Moving a requirement to a later release changes `requirements.yaml` and `backlog.yaml` in the same pull request and gives the reason.
- V2 starts after the V1 gate (`INTEGRATION-006`), V3 after the V2 gate (`INTEGRATION-007`).
