# infrastructure — Codex

Root rules: [AGENTS.md](../AGENTS.md). Specifications: [DEPLOYMENT_ARCHITECTURE.md](../docs/architecture/DEPLOYMENT_ARCHITECTURE.md), [SECURITY_POLICY.md](../docs/security/SECURITY_POLICY.md).

- The default Compose stack must start without a GPU, paid credentials or model downloads. Anything else goes in a profile.
- Pin image versions. Every service has a health check and binds to localhost or the internal network only.
- No secrets in Compose files, images or build arguments. Development defaults must be refused in production.
- Containers run as a non-root user. The model service has no internet access in deployed environments.
- Say "configuration validated" or "started and healthy", whichever was actually done.
