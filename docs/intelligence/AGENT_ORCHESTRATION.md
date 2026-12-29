# Agent Orchestration

How E13 coordinates the eight [runtime agents](AGENT_REGISTRY.md). These are product components, not development assistants. LangGraph is the proposed runtime ([ADR-0009](../decisions/ADR-0009-langgraph-orchestration.md)) and is not installed. Only state transitions exist in code.

## Sequence

```mermaid
sequenceDiagram
  participant S as A01 Supervisor
  participant D as A02/A03 Document, Imaging
  participant R as A04 Research
  participant G as A05 Reasoning
  participant V as A06 Verification
  participant C as A07 Contradiction
  participant P as E22 Safety
  participant H as Human reviewer
  S->>D: observation ids
  D-->>S: claims, information gaps
  S->>R: question or claims
  alt no evidence
    R-->>S: EVIDENCE_NOT_FOUND
    S->>P: abstain (SAFE-04)
  else evidence
    R-->>S: evidence chunk ids
    S->>G: observations and chunks
    G-->>S: UNVERIFIED claims
    S->>V: claim ids and text only
    V-->>S: VerificationResult
    S->>C: observations and verdicts
    C-->>S: Contradictions
    S->>P: all ids
    P-->>S: ALLOW_FOR_REVIEW, ABSTAIN or BLOCK
    S->>H: review task
  end
```

A08 runs after the safety gate or on a report request, and its draft goes to the reviewer.

## Fixed structure, limited autonomy

- The graph per workflow is code. A01 selects optional steps and cannot remove mandatory ones: citation check, verification, contradiction detection, safety gate, review.
- E13 validates every plan before running it. An invalid plan is rejected, not corrected.
- Agents exchange ids through `WorkflowState`. Clinical content stays in PostgreSQL.
- A tool call is executed only if the tool is on the calling agent's allow-list and the workspace matches.

## State

`WorkflowState.state` follows the shared job state machine:

| Phase | Job state |
| --- | --- |
| E01, E02 | `VALIDATING` |
| Planning, extraction, retrieval, fusion, reasoning | `PROCESSING` |
| E12, E19, E18, E22 | `VERIFYING` |
| Waiting for a person | `AWAITING_REVIEW` |

A checkpoint is written after each step and increments `checkpoint_seq`. Resume restarts the first step without a terminal status. Steps must therefore be idempotent.

## Budgets, timeouts and retries

- The job budget comes from `AnalysisRequest.budget`; agent budgets in the registry are caps inside it.
- Cost is checked before each call. A call that could exceed the remainder is not started.
- Retries apply to `TIMEOUT`, `PROVIDER_ERROR` and one malformed output. Safety, permission and missing-model errors are never retried.

## Independence of verification

1. A06 has its own `AgentRun`, context and retrieval.
2. Its input is built from claim text and ids. Generator rationale is not in the state it can read.
3. The router must choose a different model than for A05, otherwise the verdict is `VERIFIER_UNAVAILABLE`.
4. A06 cannot edit claims; it only submits a verdict.

## Failure outcomes

| Event | Outcome |
| --- | --- |
| Optional agent fails (A02, A03, A07 narrative) | Continue with limitation |
| No evidence or no grounded claim | `ABSTAINED` |
| Verifier unavailable | Claims remain `UNVERIFIED`; the reviewer sees why |
| Safety policy error | `BLOCK`, job `FAILED` |
| Budget exceeded | Stop with `BUDGET_EXCEEDED` |
| Worker lost | Resume from checkpoint, or `FAILED` after the retry limit |

## Tests required before an agent is enabled

Plan without mandatory step rejected; tool outside the allow-list rejected; injected instruction ignored; verifier prompt contains no generator rationale; kill and resume; budget stop; cancellation.
