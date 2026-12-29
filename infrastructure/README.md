# Infrastructure

Owner: Codex (platform division). Status: `SCAFFOLDED`, local development only.

| Path | Contents |
| --- | --- |
| [`../docker-compose.yml`](../docker-compose.yml) | Local stack |
| [`../docker-compose.gpu.yml`](../docker-compose.gpu.yml) | GPU reservation for the inference worker |
| [`docker/`](docker/README.md) | Compose overrides |
| [`storage/`](storage/README.md) | SeaweedFS start and bucket scripts |
| [`auth/`](auth/README.md) | Identity provider notes |
| [`monitoring/`](monitoring/README.md) | Deferred observability stack |
| [`deployment/`](deployment/README.md) | Deployment prerequisites |

## Services

| Service | Image | Profile | Networks | Host port |
| --- | --- | --- | --- | --- |
| postgres | `postgres:17-alpine` | default | data | none |
| redis | `redis:8-alpine` | default | data | none |
| qdrant | `qdrant/qdrant:v1.21.0-unprivileged` | default | data | none |
| object-storage | `chrislusf/seaweedfs:4.59` | default | data | none |
| migrate, object-storage-init | one-shot | default | data | none |
| backend | built | default | web, data, inference | 127.0.0.1:8000 |
| frontend | built | default | web | 127.0.0.1:3000 |
| model-service | built | `inference` | inference | none |
| keycloak | `keycloak/keycloak:26.8.4` | `identity` | web | 127.0.0.1:8080 |

`data` and `inference` are internal networks: containers that sit only on them have no outbound access (SEC-07). All containers run as non-root with all capabilities dropped and `no-new-privileges`.

## Known limits

- Qdrant has no API key; it is reachable only inside `data`, or on loopback with `--host-ports`. A key is required before any shared deployment.
- Traffic between containers is not encrypted. SEC-08 applies to every environment beyond a developer machine.
- Image tags are pinned but digests are not.
- There is no worker container because no Celery worker exists yet.
