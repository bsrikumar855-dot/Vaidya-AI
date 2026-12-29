# AI Safety

Design for E22 and the safety boundary around agents. Status: NOT_STARTED. Product policy is in [MEDICAL_SAFETY_POLICY.md](../security/MEDICAL_SAFETY_POLICY.md); rule texts are in [requirements.yaml](../product/requirements.yaml).

## The gate

E22 is ordinary code: a pure function of contracts and a versioned policy. It makes no model call, and no agent, prompt, user role or configuration flag can skip it. If the policy cannot be read or a rule raises an error, the result is `BLOCK`.

| Rule | Where it is detected | Result |
| --- | --- | --- |
| SAFE-01 missing checkpoint | E14, model service | Engine `UNAVAILABLE`, `MODEL_UNAVAILABLE` |
| SAFE-02 unsupported modality | E01, E06 | Rejected, `UNSUPPORTED_MODALITY` |
| SAFE-03 unreadable OCR | E03 | Marked; `ABSTAIN` if nothing is readable |
| SAFE-04 no evidence | E09 | `ABSTAIN` |
| SAFE-05 bad citation | E12 | `BLOCK` for that claim |
| SAFE-06 contradiction | E18 | `ALLOW_FOR_REVIEW`, contradiction attached |
| SAFE-07 no verifier | E19 | `ALLOW_FOR_REVIEW` as `UNVERIFIED` only |
| SAFE-08 uncalibrated confidence | E20 | Set to null or labelled |
| SAFE-09 unauthorized | API | Denied before any engine runs |
| SAFE-10 budget exceeded | E13 | Stop, `BUDGET_EXCEEDED` |
| SAFE-11 invalid output | Every model adapter | Rejected |
| SAFE-12 unreviewed | API, report service, interface | Labelled; approval impossible |

`triggered_rules` lists every rule that applied, including those that only attach a label.

## Agent boundary

- Tools come from an allowlist per agent; arguments are validated in code.
- Agents hold no credentials, cannot reach the database directly and cannot change budgets, roles or policy.
- Text from documents, literature and other agents is untrusted input.
- Agent output is a proposal until validated, verified and reviewed.

## Out of scope by design

Emergency triage, treatment or dosing instructions for a person, autonomous diagnosis, and automatic approval. Requests of this kind are refused with a plain explanation and the research-use statement.

## Changing the policy

A pull request with rule tests, a new `policy_version`, review by both division owners and approval by the repository owner. Loosening a rule needs evaluation evidence and an ADR. Past decisions keep the version they were made with.

Acceptance: at least one positive and one negative test per rule, identical output for identical input, and a test proving that no workflow reaches `AWAITING_REVIEW` without a `SafetyDecision`.
