# Claude Code Handoff — Intelligence Division

**Gate:** start after `FOUNDATION-009`. Common rules: [AGENTS.md](../../AGENTS.md).

## Current state (2026-12-29)

Phase 1 intelligence work is on `feature/claude-intelligence`. Read the [implementation status](../development/CLAUDE_IMPLEMENTATION_STATUS.md) first. Next: run live literature and embedding checks once their hosts are allowed, then the chest X-ray model if the owner approves it.

## Scope

E01–E24, A01–A08, the model service, knowledge ingestion, datasets and AI evaluation. Paths: [OWNERSHIP_MATRIX.md](../development/OWNERSHIP_MATRIX.md). You are also accountable for `packages/shared-contracts/`, with Codex reviewing every change.

## What exists

- Contracts and validation: `packages/shared-contracts/`.
- Engine protocol and result helpers: `intelligence/contracts/`. Registries: `intelligence/registry/`.
- Model manifests, all `UNAVAILABLE`: `model-service/manifests/`.
- No engine, agent, prompt, index, dataset or model.

## Read first

[ENGINE_CONTRACTS](../intelligence/ENGINE_CONTRACTS.md) · [AI_ARCHITECTURE](../intelligence/AI_ARCHITECTURE.md) · [AI_SAFETY](../intelligence/AI_SAFETY.md) · [ANTI_HALLUCINATION](../intelligence/ANTI_HALLUCINATION.md) · [WORKFLOWS](../architecture/WORKFLOWS.md) · [AI_EVALUATION](../evaluation/AI_EVALUATION.md)

## First tasks, in order

These need nothing from the platform:

1. `TEST-001` — synthetic dataset with ground truth. Everything is measured against it.
2. `KNOWLEDGE-001` — read and record the terms of the ten sources.
3. `MODEL-002` — verify chest X-ray candidates at their sources. Long lead time.
4. `ENGINE-023` — evaluation runner.
5. `MODEL-001` — OCR model selection.
6. `MODEL-003` — inference service with checksum enforcement.

Once `BACKEND-009` is merged:

7. `ENGINE-024` — run recording, then `INTEGRATION-002` with Codex.
8. `ENGINE-014` — routing and provider adapters (needs decision B-08).
9. `ENGINE-001`, `ENGINE-002`, `ENGINE-003`, `KNOWLEDGE-005`, `ENGINE-004`, `ENGINE-005`, `AGENT-002` — the document slice (needs decision B-01).
10. `ENGINE-008`, `KNOWLEDGE-002` — knowledge ingestion.

Continue with P3 in [MASTER_BACKLOG.md](../development/MASTER_BACKLOG.md).

## Traps

- A Pydantic model alone does not enforce cross-field safety rules. Use `parse()`.
- Do not simulate a missing dependency to unblock yourself. `UNAVAILABLE` is the right output.
- The verifier must not see the generator's reasoning, and separate prompts in one call are not independence.
- medspaCy 1.3.1 publishes no Python 3.11 wheel. Test the source install before building on it.
- Do not benchmark on data the model was trained on; common chest X-ray sets overlap with common checkpoints.
