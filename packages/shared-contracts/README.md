# Shared Contracts

The one definition of every object that crosses a component boundary. Accountable owner: Claude Code; changes also need Codex review ([ownership](../../docs/development/OWNERSHIP_MATRIX.md)).

**Status:** 26 contracts at version 1.0.0, generated and tested in Python and TypeScript. They define shape only; no feature produces them yet.

| Path | Content | Edit by hand? |
| --- | --- | --- |
| `schemas/v1/*.schema.json` | Canonical JSON Schema 2020-12 | Yes |
| `state-machines/job-state.json` | Canonical job transitions | Yes |
| `examples/valid`, `examples/invalid/cases.json` | Synthetic examples used by both test suites | Yes |
| `python/vaidya_contracts/models.py`, `contracts.bundle.json`, `job-state.json` | Generated | No |
| `typescript/contracts.ts`, `bundle.json`, `job-state.json` | Generated | No |

## Use

```python
from vaidya_contracts import models, parse

result = parse(models.EngineResult, payload)  # canonical schema, then typed model
```

```ts
import { canTransition, type JobStatus } from "@vaidya/shared-contracts";
```

Building `models.EngineResult(...)` directly checks shape only. Safety rules that span fields, such as "an unavailable engine returns no findings" or "SUPPORTED needs a verifier run and a citation", exist only in the JSON Schema. Always call `parse()` or `validate()` where data enters or leaves a component.

## Change a contract

1. Edit the schema, and add or change the example. Add an invalid case for every new rule.
2. Regenerate and test:

```bash
uv run python packages/shared-contracts/generate.py
```

```bash
uv run pytest packages/shared-contracts
```

```bash
npm test -w @vaidya/shared-contracts
```

3. Follow the versioning and review rules in [SHARED_CONTRACTS.md](../../docs/handoff/SHARED_CONTRACTS.md).

CI runs `generate.py --check` and fails when generated files are stale.
