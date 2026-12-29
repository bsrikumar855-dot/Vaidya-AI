# Event Contracts

Owner: Codex (platform). **Status: PLANNED** (FR-1102). No event stream exists yet.

## Job event stream

`GET /api/v1/workspaces/{workspace_id}/jobs/{job_id}/events` returns `text/event-stream`. The payload is the shared [JobEvent](../../packages/shared-contracts/schemas/v1/job-event.schema.json) contract.

```text
id: 3
event: step_started
data: {"schema_version":"1.0.0","job_id":"…","seq":3,"event_type":"step_started","state":"PROCESSING","component":"E03", …}

```

| `event` | When | `previous_state` |
| --- | --- | --- |
| `state_changed` | The job moved along the state machine | Set, except for the first event |
| `step_started` / `step_completed` / `step_failed` | An engine or agent step changed; `component` names it | Null |
| `heartbeat` | Every 15 s without another event | Null |

Rules:

1. `seq` starts at 1, increases by 1 per persisted event and is the SSE `id`. Events are stored in PostgreSQL before they are published, so the stream is a view of the record, not the record itself.
2. Heartbeats are not persisted. They repeat the last `seq` in the payload and omit the SSE `id` line, so they never move the resume point.
3. A `step_failed` event does not mean the job failed. Only `state_changed` with a terminal state does.
4. Events carry identifiers, states and safe messages, never clinical content. Clients fetch results through the API after the job finishes.

## Resume

The browser resends the last id as `Last-Event-ID`. The server first replays persisted events with a greater `seq`, then continues live. Without the header it replays from the beginning. An id larger than the newest `seq` is answered with 422 `VALIDATION_FAILED`.

Clients must ignore an event whose `seq` they have already handled, because replay and live delivery may overlap.

## End of stream

After the event with a terminal state the server closes the connection. Browsers reconnect automatically, so the client must call `EventSource.close()` when it sees a terminal state. Reconnecting to a finished job replays its events and closes again.

`AWAITING_REVIEW` is not terminal but can last for days. The server closes the stream after 5 minutes in that state; clients then poll `GET /jobs/{job_id}`.

## Authorization and limits

- Session and workspace membership are checked on connect and re-checked at every heartbeat; losing access closes the stream.
- `EventSource` sends cookies on same-origin requests, so the frontend and API share an origin in deployment.
- At most 5 concurrent streams per user (initial value, to be tuned); excess connections get 429.
- Proxies must not buffer: responses carry `Cache-Control: no-store` and `X-Accel-Buffering: no`.

If streaming is unavailable, polling `GET /jobs/{job_id}` every 5 s gives the same final result.

## Internal events

Workers publish a notification containing only `job_id` and `seq` to Redis after the database commit; API processes read the event from PostgreSQL. A lost notification therefore delays an event until the next heartbeat, when the API re-reads the table, and never loses it.

Audit events are separate: [AuditEvent](../../packages/shared-contracts/schemas/v1/audit-event.schema.json) rows are written in the same transaction as the action they describe and are not streamed.
