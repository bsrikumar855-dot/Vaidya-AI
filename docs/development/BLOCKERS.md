# Blockers

Open items that limit progress. Close one by moving it to the last section with a date and the evidence.

| ID | Blocker | Affects | Needed from | Until then |
| --- | --- | --- | --- | --- |
| B-01 | PyMuPDF is AGPL-3.0 or commercially licensed (checked on PyPI, December 2026) | `ENGINE-003` | Owner: buy a licence, accept AGPL for the product, or use a permissive library such as pypdfium2 or Docling | Do not install it |
| B-02 | No licence file | Contributions and reuse | Owner chooses a licence, or states that rights are reserved | Outside contributions cannot be accepted |
| B-03 | The repository is public | Everything committed | Owner confirms this is intended | Treat every commit as published; no licensed terminology, weights or data |
| B-04 | No PRD beyond the master brief | All requirements | Owner supplies it or confirms the brief is complete | [requirements.yaml](../product/requirements.yaml) is provisional |
| B-05 | Weights, licences and checksums unverified for every model | `MODEL-001`, `MODEL-002`, `MODEL-005`–`MODEL-011` | Claude Code verifies at the source; owner accepts restrictions | All models `UNAVAILABLE` |
| B-06 | No licensed medical image or report dataset | `MODEL-004`, `NFR-06` | Owner: data-use agreements and required training | Synthetic data only, which cannot show clinical performance |
| B-07 | No GPU in the hosted environment | `MODEL-004`, V2 models | Owner: GPU host or budget | CPU-sized models |
| B-08 | No LLM provider policy | `ENGINE-014` and every agent | Owner: permitted providers, data classes, region and spending limit | `allow_external_providers` stays false |
| B-09 | No clinical reviewer | Thresholds, V1 gate `INTEGRATION-006` | Owner names a qualified person | No clinical wording or threshold is final |
| B-10 | No GitHub identities | [CODEOWNERS](../../CODEOWNERS) | Owner supplies accounts or teams | Ownership by document only |
| B-11 | Branch protection not configured | Merge safety | Owner enables it; the session has no admin rights | Reviews rely on discipline |
| B-12 | Source terms not read (WHO, NICE, LOINC and others) | `KNOWLEDGE-001`, `KNOWLEDGE-004`, `KNOWLEDGE-005` | Claude Code records them; LOINC needs an account holder | Metadata and links only |
| B-13 | Hosting target not chosen | `DEVOPS-002` onwards | Owner | Local Compose only |
| B-14 | Regulatory position not assessed | Any clinical use | Qualified adviser | Research and educational use only |
| B-15 | NICE bars AI use of its content without a syndication licence ([sources.yaml](../../knowledge/source-registry/sources.yaml)) | `KNOWLEDGE-004` | Owner: obtain a licence or drop the source | NICE stays disabled |
| B-16 | TorchXRayVision weights are published under CC BY 4.0, but some training sets (MIMIC-CXR, CheXpert) carry restrictive terms | `MODEL-002` | Owner: accept or reject weights trained on restricted data | Model stays `UNAVAILABLE` |
| B-17 | GSAP uses a custom licence, not an open-source one | Advanced motion in `frontend/` | Owner accepts its terms | GSAP not installed |
| B-18 | medspaCy 1.3.1 publishes no wheel and pins older spaCy | `ENGINE-004` | Claude Code tests a source install or isolates E04 | Not installed |
| B-19 | GitGuardian reports five "Generic Password" hits on commit `6815aab`. All are the text `${…PASSWORD:?run make setup}` in `docker-compose.yml`; no secret was committed | That check on the pull request | Owner marks the incident as a false positive | The check stays red; history is not rewritten |
| B-20 | Docker is unavailable in the platform verification environment | Compose, live Keycloak sign-in, full-stack service probes | CI or Docker-capable host with a synthetic Keycloak user | PostgreSQL, fixture OIDC and frontend checks run independently |
| B-21 | [ADR-0021](../decisions/ADR-0021-durable-execution-records.md) awaits review | `BACKEND-020`, `BACKEND-009`, durable execution integration | Repository owner and intelligence division | Continue independent platform work. Execution tables remain pending |
| B-22 | Production ClamAV service and signatures are unverified | Production artifact acceptance and `SECURITY-002` | A private deployment with maintained signatures and matching stream limits | Unavailable scanning leaves files quarantined. Native ClamAV coverage uses a benign fixture signature |
| B-23 | Production retention policy, scheduler activation and provider recovery drill are pending | Production erasure, `SECURITY-005` and `DEVOPS-003` | Repository owner and deployment operator | Schedule templates, offline replay and version deletion cover platform data. Backup capture, rotation and recovery when the newer source is lost need deployment controls |
| B-24 | Tested SDK generator releases failed the npm dependency audit | `INTEGRATION-001` | Platform division | Existing API client remains available. The prototype needs a TypeScript 6-compatible generator that passes the audit |
| B-25 | The Groq account used here allows 100 requests a day | Live tests and evaluation | Owner: higher tier, or accept slow evaluation | The verifier reports unavailable |

## Closed

- B-20 (2026-12-29): the owner allowed the literature and Hugging Face hosts in their environment. Live connector calls and the dense retrieval evaluation then ran.
- Open within B-05: `CVE-2026-137940` in Pillow 13.0.0 (`ImageMath` divide or modulo by -1, unused here) has no fixed release. CI ignores this one advisory, approved by the owner on 2026-12-29; remove the ignore once a fixed Pillow exists.
