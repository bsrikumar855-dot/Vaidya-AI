# Identity provider

Status: `PLANNED`. The `identity` profile starts Keycloak in development mode with an empty configuration. The backend does not validate tokens yet and no realm exists.

```bash
python scripts/dev.py dev --profile identity
```

The BACKEND and SECURITY backlog tasks must add a realm export here (without users or secrets), one confidential client for the backend and one PKCE client for the frontend, and the five roles from [PROJECT_CONTEXT.md](../../docs/handoff/PROJECT_CONTEXT.md). `start-dev` and its embedded database are not acceptable beyond a developer machine.
