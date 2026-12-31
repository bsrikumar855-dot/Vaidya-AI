# Product Requirements Document

The [Vaidya AI Master PRD v2.0](source/Vaidya_AI_Master_PRD.pdf) is the product reference. The [PRD backlog map](../development/PRD_BACKLOG_MAP.md) connects it to repository requirements and tasks, including gaps that still need acceptance criteria. This page summarizes the repository scope first established in the [Phase 0 master brief](source/PHASE_0_MASTER_BRIEF.md).

The binding requirement texts are in [requirements.yaml](requirements.yaml). This page explains scope; the pages below add detail.

| Question | Document |
| --- | --- |
| Why and for whom | [Vision](PRODUCT_VISION.md), [personas](USER_PERSONAS.md) |
| What users do | [User stories](USER_STORIES.md) |
| What the system must do | [Functional](FUNCTIONAL_REQUIREMENTS.md) and [non-functional requirements](NON_FUNCTIONAL_REQUIREMENTS.md) |
| When it is accepted | [Acceptance criteria](ACCEPTANCE_CRITERIA.md) |
| In which release | [Release scope](RELEASE_SCOPE.md) |

## Problem

Clinical information about one subject is scattered over reports, scans, images and literature. General language models summarize it fluently but do not reliably show sources, expose disagreement or say when they do not know. Vaidya AI treats those three properties as the product.

## Modules

| Module | Name | Outcome for the user | Route |
| --- | --- | --- | --- |
| M01 | Authentication and Workspace Management | Work only with data they may see | `/login`, `/onboarding`, `/settings`, `/admin` |
| M02 | Clinical Command Center | See what needs attention | `/dashboard` |
| M03 | Clinical Case Management | Keep artifacts and analyses of one subject together | `/cases`, `/cases/[id]` |
| M04 | Medical Document Intelligence Studio | Turn a report into values linked to their place on the page | `/documents` |
| M05 | Medical Imaging Studio | View an image with model observations and limitations | `/imaging` |
| M06 | Clinical Claim Verification Studio | Learn what evidence supports or contradicts a claim | `/claims` |
| M07 | Medical Research Copilot | Get a cited answer or an honest "not enough evidence" | `/research` |
| M08 | Multimodal Intelligence Workspace | Relate documents, images and literature | `/multimodal` |
| M09 | Longitudinal Case Intelligence | See comparable change over time | `/timeline` |
| M10 | Evidence Graph Explorer | Follow a finding to its sources and conflicts | `/evidence` |
| M11 | AI Execution Observatory | Inspect what ran, when, at what cost and what failed | `/workflows` |
| M12 | Clinical Review and Report Studio | Approve, reject or correct, then export | `/reviews`, `/reports` |

## Inputs and outputs

- **Inputs, V1:** medical PDFs, scanned and laboratory reports, clinical notes, discharge summaries, natural-language claims, chest X-ray images including DICOM, historical observations, literature and structured data. CT and MRI follow in V2; dermatology, pathology, voice and further languages in V3.
- **Outputs, V1:** structured observations and entities, source-linked measurements, imaging observations with model provenance, claim assessments with supporting and contradicting passages, longitudinal comparisons, evidence graphs, explainability artifacts, limitations, reviewable findings, versioned PDF and JSON reports, and execution provenance.

## Principles that settle trade-offs

1. Evidence before conclusions: no source, no finding.
2. Specialized models before generic reasoning.
3. Independent verification before verified status.
4. Explicit uncertainty before false confidence: `null` beats an invented score.
5. Human oversight before approval.
6. Real execution before completion claims.
7. Transparency before visual impressiveness.

## Not in scope

Diagnosis or treatment advice to patients, autonomous clinical decisions, emergency use, electronic health record write-back, regulatory submission, and processing of identifiable patient data. Regulatory classification must be assessed by a qualified person before any clinical use.

## Assumptions to confirm with the owner

- One deployment serves several isolated workspaces.
- English only until V3.
- V1 runs on CPU; imaging latency on CPU is unmeasured.
- Approval means "reviewed for research use", not clinical sign-off.
