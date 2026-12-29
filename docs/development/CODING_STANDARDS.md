# Coding Standards

Tools enforce formatting and most style (`make lint`, `make typecheck`). This page covers what they cannot.

## Both languages

- Names use the project vocabulary: *observation*, *claim*, *citation*, *run*. "Diagnosis" is not a synonym for observation.
- Parse at the boundary, then trust the type. No defensive checks for states the type excludes.
- Raise or return a specific error with a code from `ErrorCode`. No bare `except`, no swallowed failure, no default value that hides one.
- No clinical content or secrets in logs, exceptions, metric labels or URLs.
- Time is timezone-aware UTC. Money and measurements carry their unit.
- Prefer a function over a class, and existing code over a new helper. Add an abstraction when a second real use exists.

## Python

- 3.11, Ruff, mypy strict. `Any` needs a comment outside of parsing code.
- `async` in the API layer; blocking or CPU-heavy work goes to a worker.
- Validate contract payloads with `vaidya_contracts.parse()`. Never edit `models.py`.
- Randomness is seeded and recorded wherever a result can be stored.
- SQL only through SQLAlchemy with bound parameters, inside repositories.

## TypeScript and React

- Strict mode, no `any`, no non-null assertion on data from the network.
- Server components by default; `"use client"` only for interaction.
- Server state in TanStack Query, shared interface state in Zustand, everything else local. Add either library when the first feature needs it.
- Colours, spacing and motion come from tokens. Every interactive element works by keyboard and has a name.

## Tests

- Name the behaviour: `test_missing_checkpoint_returns_model_unavailable`.
- Cover the refusal path first for anything touching safety, access or money.
- No network in unit tests; recorded responses hold synthetic content.

## Dependencies

Check maintenance, licence, Python 3.11 or Node 22 support and size. Record it in [TECH_STACK.md](../architecture/TECH_STACK.md). Copyleft or non-commercial licences need the owner's decision before the package is added.
