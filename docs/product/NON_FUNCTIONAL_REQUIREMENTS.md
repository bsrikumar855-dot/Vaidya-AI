# Non-Functional Requirements

Texts: [requirements.yaml](requirements.yaml). All numeric values are **targets that nobody has measured yet**.

## Quality

| ID | How it is measured | Notes |
| --- | --- | --- |
| NFR-01, NFR-02 | `TEST-002` load test | Proposed reference load: 50 concurrent users, 10,000 cases, 4 vCPU API host. Confirm or change it before the test, not after. |
| NFR-03 | axe in CI, manual keyboard and screen-reader pass | Graphs, images and charts need a text or list equivalent. |
| NFR-04 | Kill a worker during each job state | "Resume" must not repeat a completed, paid step. |
| NFR-05 | Search exported logs and traces for seeded synthetic text | Applies to Langfuse as well. |
| NFR-06 | `EvaluationResult` linked from the manifest or registry | No result, no enablement. |
| NFR-07 | Start Compose on a clean machine without credentials | Missing capabilities show as unavailable. |
| NFR-08 | `make test-contracts` and generated-file check | Rules: [SHARED_CONTRACTS.md](../handoff/SHARED_CONTRACTS.md). |

## Medical safety: SAFE-01 to SAFE-12

Deterministic rules applied by the safety gate (E22) and at the boundary where each problem appears. Enforcement points: [MEDICAL_SAFETY_POLICY.md](../security/MEDICAL_SAFETY_POLICY.md).

## Security: SEC-01 to SEC-13

Controls: [SECURITY_POLICY.md](../security/SECURITY_POLICY.md). Threats: [THREAT_MODEL.md](../security/THREAT_MODEL.md).

## Not claimed

No certification, regulatory clearance or compliance with any health-data law is claimed or implied by these requirements.
