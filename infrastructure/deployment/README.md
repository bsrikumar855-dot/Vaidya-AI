# Deployment

Status: `NOT_STARTED`. No hosting target has been chosen and the compose stack is not a production configuration. Kubernetes is out of scope until measured load justifies it.

Before any shared environment exists it needs: TLS termination, managed secrets, authentication and workspace isolation (SEC-01 to SEC-03), encrypted volumes and backups (SEC-08), a tested restore, image digests, and the gates in [RELEASE_QUALITY_GATES.md](../../docs/evaluation/RELEASE_QUALITY_GATES.md). See [DEPLOYMENT_ARCHITECTURE.md](../../docs/architecture/DEPLOYMENT_ARCHITECTURE.md).
