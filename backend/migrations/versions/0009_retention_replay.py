"""Grant an offline restore role access to platform tombstones and holds."""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        DO $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'vaidya_restore') THEN
            CREATE ROLE vaidya_restore NOLOGIN;
          END IF;
        END $$;
        GRANT SELECT (workspace_id, id, legal_hold, erasure_requested_at),
          UPDATE (legal_hold, erasure_requested_at, erased_at, updated_at)
          ON cases TO vaidya_restore;
        GRANT SELECT (workspace_id, case_id, id, erasure_requested_at),
          UPDATE (erasure_requested_at, erased_at) ON artifacts TO vaidya_restore;
    """)
    for table in ("cases", "artifacts"):
        op.execute(f"""
            CREATE POLICY restore_scope ON {table} TO vaidya_restore
            USING (workspace_id = nullif(current_setting('app.workspace_id', true), '')::uuid)
        """)


def downgrade() -> None:
    for table in ("cases", "artifacts"):
        op.execute(f"DROP POLICY restore_scope ON {table}")
    op.execute("""
        REVOKE SELECT (workspace_id, id, legal_hold, erasure_requested_at),
          UPDATE (legal_hold, erasure_requested_at, erased_at, updated_at)
          ON cases FROM vaidya_restore;
        REVOKE SELECT (workspace_id, case_id, id, erasure_requested_at),
          UPDATE (erasure_requested_at, erased_at) ON artifacts FROM vaidya_restore;
    """)
