# Docker overrides

`compose.host-ports.yml` publishes PostgreSQL, Redis, Qdrant and object storage on 127.0.0.1 so the backend or tests can run outside Docker:

```bash
python scripts/dev.py dev --host-ports
```

It attaches the data stores to an extra non-internal network, because Docker does not publish ports from an internal one. Do not use it outside local development.
