# Scheduled platform retention

The systemd template runs one workspace sweep daily per enabled timer. It catches up after downtime and spreads start times by up to 30 minutes. Install it on the approved maintenance host after completing a dry run and confirming the retention policy.

1. Install the backend and its project environment at `/opt/vaidya`, or override the service paths. Create the unprivileged `vaidya-retention` host user and group. Apply migration `0009`.
2. Place `vaidya-retention@.service` and `vaidya-retention@.timer` in `/etc/systemd/system`. Add a root-owned, mode `0600` environment file at `/etc/vaidya/retention/WORKSPACE_UUID.env` for each approved workspace. Configure `DATABASE_URL` for the maintenance login and the S3 settings described in the [erasure runbook](../../docs/database/DATA_LIFECYCLE.md#run-platform-erasure).
3. Run the workspace command without `--apply` and review the preview. Set `RETENTION_OPTIONS` to approved arguments such as `--limit 25 --max-batches 25`. Add `--quarantine-days` with the approved duration to enable expiry. An unset value processes explicit requests only.
4. Reload systemd, then enable the workspace timer with `systemctl enable --now vaidya-retention@WORKSPACE_UUID.timer`. Check the first approved run with `journalctl -u vaidya-retention@WORKSPACE_UUID.service`.

The sweep reports counts and returns nonzero when retries remain or its batch budget is exhausted. Inspect failed units, then rerun the service as needed. Each sweep begins without a cursor so failed items remain eligible. Pause timers on the recovery target during restore. [Backup replay](../../docs/database/DATA_LIFECYCLE.md#replay-erasure-after-restore)
