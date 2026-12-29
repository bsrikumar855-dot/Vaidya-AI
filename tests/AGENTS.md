# tests — Codex

Root rules: [AGENTS.md](../AGENTS.md). Specification: [TESTING_STRATEGY.md](../docs/evaluation/TESTING_STRATEGY.md).

- Unit tests live beside their package. This directory is for contract, integration, end-to-end, security, regression and load tests that cross packages.
- Mark tests that need services with `integration`. They skip with a reason when the service is not configured, and a skip is never reported as a pass.
- Use synthetic data only, with obviously fictional content.
- A safety or isolation regression blocks merging. Do not mark it as an expected failure.
