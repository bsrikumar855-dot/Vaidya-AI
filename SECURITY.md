# Security Policy

Vaidya AI is a pre-release research and educational project. No version is supported for clinical use or for processing real patient data.

## Reporting a vulnerability

Use GitHub private vulnerability reporting: repository **Security** tab → **Report a vulnerability**. Do not open a public issue.

> The repository owner must enable private vulnerability reporting (Settings → Code security). Until that is confirmed, no private reporting channel exists; open an issue that asks for one **without** describing the vulnerability.

Include the affected commit, component, reproduction steps with synthetic data, and impact. Never attach patient data, credentials or tokens. No response time is promised yet.

## If you find real patient data or a secret in the repository

Treat it as a vulnerability, not a bug: do not copy it, and follow [Incident response](docs/runbooks/INCIDENT_RESPONSE.md). A leaked credential must be revoked; deleting the commit is not enough because the repository is public.

## Design documents

- [Security architecture and controls](docs/security/SECURITY_POLICY.md)
- [Threat model](docs/security/THREAT_MODEL.md)
- [Medical safety policy](docs/security/MEDICAL_SAFETY_POLICY.md)

No regulatory compliance is claimed.
