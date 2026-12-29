# intelligence — Claude Code

Root rules: [AGENTS.md](../AGENTS.md). Specifications: [ENGINE_REGISTRY.md](../docs/intelligence/ENGINE_REGISTRY.md), [ENGINE_CONTRACTS.md](../docs/intelligence/ENGINE_CONTRACTS.md), [AGENT_REGISTRY.md](../docs/intelligence/AGENT_REGISTRY.md), [AI_SAFETY.md](../docs/intelligence/AI_SAFETY.md).

- The import package is `intelligence`; this directory is its root. Add new subpackages to `pyproject.toml`.
- `registry/*.yaml` is canonical. Change an engine or agent specification there, then run `make generate`.
- Do not import `backend`, web frameworks or a database session. Receive data through contracts and return contracts.
- An engine's `check_readiness` must fail when a model, provider or index is missing. Do not catch that and continue.
- Prompts are versioned files under `prompts/`, never inline strings. Delimit untrusted text as data.
- LLM output is parsed against a contract and rejected when invalid. An LLM's own confidence is not a confidence value.
- Verification (E19, A06) must not receive the generator's reasoning.
- Runtime agents (`A01`–`A08`) are product components. They are unrelated to the coding agents that develop this repository.
