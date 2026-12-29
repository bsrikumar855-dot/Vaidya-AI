# Identity provider

```sh
python scripts/dev.py setup
python scripts/dev.py dev --profile identity
```

1. Open the Keycloak administration console at `http://localhost:8080` using the bootstrap admin values generated in `.env`. Use the configured Keycloak port if it differs.
2. In realm `vaidya`, create a synthetic development user and assign credentials for that user. Give the account a display name. The imported realm contains the client configuration and no user accounts.
3. Open `http://localhost:3000/login` and sign in with the test user. The callback is `http://localhost:3000/api/v1/auth/callback` and the application manages workspace roles after the provider establishes identity. For an alternate frontend port, register its callback URI on the client and use the same frontend origin in application settings.

The optional profile uses Keycloak's public client with required S256 PKCE. The Next.js proxy forwards the callback and cookies through the frontend origin. Keycloak publishes browser-facing URLs using its configured public hostname and serves discovery, code exchange and signing keys over the private Compose network. An imported realm persists in the Keycloak data volume.

For other deployments, configure `OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `OIDC_REDIRECT_URI` and `OIDC_RETURN_URL` in the backend. Register the exact callback URI with the provider. `OIDC_DISCOVERY_BASE_URL` may point to a private discovery origin for a provider that publishes distinct back-channel URLs. The backend uses an allowlist of RS256 ID tokens and requires a confidential client and HTTPS URLs in production. Keep Keycloak's development mode and embedded database on developer machines.

With the identity profile running and a synthetic Keycloak user available, set `E2E_BASE_URL`, `E2E_KEYCLOAK_ORIGIN`, `E2E_KEYCLOAK_USERNAME` and `E2E_KEYCLOAK_PASSWORD` in the test process environment. Run `npm run e2e -w @vaidya/frontend -- identity.spec.ts` to verify browser sign-in and session revocation. The real-provider test skips when its required settings are absent.
