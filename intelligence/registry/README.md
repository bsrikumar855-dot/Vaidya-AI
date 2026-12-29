# Registry

`engines.yaml` and `agents.yaml` are the canonical specifications. `specs.py` validates them strictly: unknown contracts, error codes or malformed requirement ids fail on load. `models.py` loads model manifests and raises `ModelUnavailableError` for anything not `AVAILABLE`.

After editing YAML, run `make generate` to refresh [ENGINE_REGISTRY.md](../../docs/intelligence/ENGINE_REGISTRY.md), [AGENT_REGISTRY.md](../../docs/intelligence/AGENT_REGISTRY.md) and the component READMEs. Change `status` only with evidence in [IMPLEMENTATION_STATUS.md](../../docs/development/IMPLEMENTATION_STATUS.md).
