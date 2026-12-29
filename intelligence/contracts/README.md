# Execution contracts

- `Engine`: protocol with `validate_input`, `check_readiness`, `execute` and `validate_output`.
- `run_engine(request)`: runs the lifecycle. Use it instead of calling `execute`.
- `NotImplementedEngine`: returns a contract-valid result with status `NOT_IMPLEMENTED`, mode `UNAVAILABLE`, no findings and no confidence.
- `run_agent(agent_id, workflow)`: returns an `AgentRun` with status `UNAVAILABLE`.

To implement an engine, write a class in `engines/<directory>/`, add its package to `pyproject.toml`, and register it in `_engines()` in `engine.py`. Rules: [ENGINE_CONTRACTS.md](../../docs/intelligence/ENGINE_CONTRACTS.md). Data shapes come from [shared contracts](../../packages/shared-contracts); do not define them here.
