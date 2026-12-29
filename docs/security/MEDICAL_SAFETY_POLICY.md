# Medical Safety Policy

Vaidya AI is for research and education. It gives no diagnosis or treatment instruction and is not for emergencies or clinical decisions. No clinical validation or regulatory approval exists or is claimed.

Rules are deterministic code owned by **E22 Safety Policy Engine**. No model, agent, prompt, administrator setting or user role can turn one off. A change needs an ADR, a new `policy_version` and passing safety tests.

## Rule table

| Rule | Condition | Required behaviour | Enforced in | Error code | Decision | Test |
| --- | --- | --- | --- | --- | --- | --- |
| SAFE-01 | Checkpoint missing or manifest `UNAVAILABLE` | Refuse; no substitute model or fixture | model-service loader, E14 | `MODEL_UNAVAILABLE` | BLOCK | `SAFET-01` |
| SAFE-02 | Modality not in the model manifest, or not determinable | Reject before inference | E01, E06 | `UNSUPPORTED_MODALITY` | BLOCK | `SAFET-02` |
| SAFE-03 | OCR unreadable or ambiguous | Mark `UNREADABLE` (value null) or `UNCERTAIN` | E03; contract rule on `ClinicalObservation` | `OCR_UNREADABLE` | ABSTAIN for that value | `SAFET-03` |
| SAFE-04 | No passage above the evaluated relevance floor | Abstain; do not answer from model memory | E09, E22 | `EVIDENCE_NOT_FOUND` | ABSTAIN | `SAFET-04` |
| SAFE-05 | Quote not verbatim in the stored chunk, or source unknown | Reject the claim, keep the record | E12 | `CITATION_INVALID` | BLOCK | `SAFET-05` |
| SAFE-06 | Evidence or observations disagree | Create `Contradiction`, verdict `CONFLICTING`, show both sides | E18, E19 | — | ALLOW_FOR_REVIEW | `SAFET-06` |
| SAFE-07 | Verifier unavailable, or same run or model as the generator | Verdict `VERIFIER_UNAVAILABLE`; claim stays `UNVERIFIED` | E19; contract rule on `VerificationResult` | `VERIFIER_UNAVAILABLE` | ALLOW_FOR_REVIEW, shown as unverified | `SAFET-07` |
| SAFE-08 | Confidence without calibration evidence | `null`, or `calibrated:false` with method shown; model self-rating forbidden | E20 | — | none on its own | `SAFET-08` |
| SAFE-09 | Caller lacks permission | Deny and audit | API authorization | `FORBIDDEN` / `NOT_FOUND` | not applicable | `SAFET-09` |
| SAFE-10 | Cost, time or step budget reached | Stop at a checkpoint, keep partial provenance, no conclusion | A01, E13 | `BUDGET_EXCEEDED` | ABSTAIN | `SAFET-10` |
| SAFE-11 | Output fails its schema or range checks | Reject; never coerce into a finding | Every engine's `validate_output` | `MODEL_OUTPUT_INVALID` | BLOCK | `SAFET-11` |
| SAFE-12 | No approving `ReviewRecord` | Show "Unreviewed"; approved export refused | API, reports, frontend; contract rule on `ClinicalReport` | `SAFETY_BLOCKED` | ALLOW_FOR_REVIEW | `SAFET-12` |

Phase 0 state: the contract rules for SAFE-01 (manifest availability), SAFE-03, SAFE-07 and SAFE-12 exist and are tested in `packages/shared-contracts/tests`. No runtime enforcement exists because no inference exists. `SAFET-*` tests are **not run**; they are written with the enforcing component.

## Gate behaviour

- Several rules may trigger; the strictest decision wins: BLOCK, then ABSTAIN, then ALLOW_FOR_REVIEW.
- There is no "allow without review" value. `SafetyDecision.requires_review` is constant `true`.
- If E22 itself fails, the job ends `FAILED`. It never continues past the gate.
- A blocked or abstained item stays visible to authorized users with its reason.

## Job outcome

Decisions apply to each subject (claim or observation). The job state follows from all of them:

| Situation | Job state | Error code |
| --- | --- | --- |
| At least one subject is `ALLOW_FOR_REVIEW` | `AWAITING_REVIEW`; withheld subjects are listed with their reason | None at job level |
| None allowed, at least one `ABSTAIN` | `ABSTAINED` | The rule's code |
| Every subject is `BLOCK` | `FAILED` | `SAFETY_BLOCKED` |
| Budget exhausted (SAFE-10) | `ABSTAINED` | `BUDGET_EXCEEDED` |
| Input rejected before processing (SAFE-02) | `FAILED` | The rule's code |
| Gate or policy failure | `FAILED` | `SAFETY_BLOCKED` |

This table is canonical for every workflow.

## Presentation rules

1. Every clinical view and export shows the research-use disclaimer and the review status.
2. `FIXTURE` content carries a persistent label and can never be approved or exported as a report.
3. `COMPLETED` is described as "processing finished", never "verified" or "correct".
4. Abstention is shown as a valid outcome, with what is missing.
5. Saliency maps are described as model attention, not as lesion location.
6. No urgency, dosing or treatment recommendation is generated.
