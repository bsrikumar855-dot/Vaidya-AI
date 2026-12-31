"""Persist erasure requests, completion and case holds.

Revision ID: 0008
Revises: 0007
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("cases", "artifacts"):
        op.add_column(table, sa.Column("erasure_requested_at", sa.DateTime(timezone=True)))
        op.add_column(table, sa.Column("erased_at", sa.DateTime(timezone=True)))
    op.add_column(
        "cases", sa.Column("legal_hold", sa.Boolean(), server_default=sa.false(), nullable=False)
    )
    op.create_index(
        "ix_cases_erasure_pending",
        "cases",
        ["workspace_id", "id"],
        postgresql_where=sa.text("erasure_requested_at IS NOT NULL AND erased_at IS NULL"),
    )
    op.execute("""
        DO $$ BEGIN
          IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'vaidya_erasure') THEN
            CREATE ROLE vaidya_erasure NOLOGIN;
          END IF;
        END $$;
        GRANT UPDATE (erasure_requested_at) ON artifacts TO vaidya_app;
        GRANT SELECT (workspace_id, id, legal_hold, erasure_requested_at, erased_at),
          UPDATE (title, subject_pseudonym, status, erased_at, updated_at) ON cases TO vaidya_erasure;
        GRANT SELECT (workspace_id, case_id, id, created_at, validation_status,
                      erasure_requested_at, erased_at),
          UPDATE (erasure_requested_at, erased_at, filename)
          ON artifacts TO vaidya_erasure;
        GRANT SELECT (workspace_id, case_id), DELETE ON case_members, case_creation_responses
          TO vaidya_erasure;
        GRANT INSERT ON audit_events TO vaidya_erasure;
        GRANT SELECT (workspace_id, case_id, erasure_requested_at) ON artifacts
          TO vaidya_quarantine_cleanup;
        GRANT SELECT (workspace_id, id, legal_hold, erasure_requested_at) ON cases
          TO vaidya_quarantine_cleanup;
        CREATE POLICY case_quarantine_cleanup ON cases FOR SELECT TO vaidya_quarantine_cleanup
          USING (NOT legal_hold AND erasure_requested_at IS NULL);
        CREATE POLICY case_creation_result_live ON case_creation_responses AS RESTRICTIVE
          TO vaidya_app USING (EXISTS (
            SELECT 1 FROM cases AS parent WHERE parent.id = case_creation_responses.case_id
              AND parent.workspace_id = case_creation_responses.workspace_id
              AND parent.erasure_requested_at IS NULL
          ));
    """)
    for table in ("cases", "artifacts", "case_members", "case_creation_responses", "audit_events"):
        op.execute(f"""
            CREATE POLICY erasure_scope ON {table} TO vaidya_erasure
            USING (workspace_id = nullif(current_setting('app.workspace_id', true), '')::uuid)
        """)


def downgrade() -> None:
    op.execute("""
        DO $$ BEGIN
          IF EXISTS (SELECT 1 FROM cases WHERE legal_hold OR erasure_requested_at IS NOT NULL)
            OR EXISTS (SELECT 1 FROM artifacts WHERE erasure_requested_at IS NOT NULL) THEN
            RAISE EXCEPTION 'Cannot downgrade with active holds or erasure records';
          END IF;
        END $$;
    """)
    for table in ("cases", "artifacts", "case_members", "case_creation_responses", "audit_events"):
        op.execute(f"DROP POLICY erasure_scope ON {table}")
    op.execute("""
        REVOKE SELECT (workspace_id, id), UPDATE (title, subject_pseudonym, status, updated_at)
          ON cases FROM vaidya_erasure;
        REVOKE SELECT (workspace_id, case_id, id, created_at, validation_status),
          UPDATE (filename) ON artifacts FROM vaidya_erasure;
        REVOKE SELECT (workspace_id, case_id), DELETE ON case_members, case_creation_responses
          FROM vaidya_erasure;
        REVOKE INSERT ON audit_events FROM vaidya_erasure;
        DROP POLICY case_quarantine_cleanup ON cases;
        REVOKE SELECT (workspace_id, case_id) ON artifacts FROM vaidya_quarantine_cleanup;
        REVOKE SELECT (workspace_id, id) ON cases FROM vaidya_quarantine_cleanup;
        DROP POLICY case_creation_result_live ON case_creation_responses;
    """)
    op.drop_index("ix_cases_erasure_pending", table_name="cases")
    op.drop_column("cases", "legal_hold")
    for table in ("cases", "artifacts"):
        op.drop_column(table, "erased_at")
        op.drop_column(table, "erasure_requested_at")
