# Monitoring

Status: `DEFERRED`. Prometheus, Grafana, OpenTelemetry Collector and Langfuse are not in the compose file because nothing exports metrics or traces yet; empty dashboards would mislead.

Add them when the backend exposes a metrics endpoint (NFR-05). Requirements at that point:

- one correlation id across logs, traces and metrics;
- no clinical content in labels, spans or log messages;
- Langfuse self-hosted with prompt and completion capture off by default.

What exists today: container health checks, structured backend logs and the readiness endpoint.
