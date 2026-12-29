"""Track cleanup of redundant quarantine copies.

Revision ID: 0007
Revises: 0006
"""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("artifacts", sa.Column("quarantine_cleared_at", sa.DateTime(timezone=True)))
    op.create_index(
        "ix_artifacts_quarantine_cleanup",
        "artifacts",
        ["id"],
        postgresql_where=sa.text(
            "validation_status = 'ACCEPTED' AND quarantine_cleared_at IS NULL"
        ),
    )
    op.execute("""
        DO $$ BEGIN
          IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'vaidya_quarantine_cleanup') THEN
            CREATE ROLE vaidya_quarantine_cleanup NOLOGIN;
          END IF;
        END $$;
        GRANT SELECT (id, validation_status, quarantine_cleared_at, size_bytes, sha256),
          UPDATE (quarantine_cleared_at) ON artifacts TO vaidya_quarantine_cleanup;
        CREATE POLICY artifact_quarantine_cleanup ON artifacts TO vaidya_quarantine_cleanup
          USING (validation_status = 'ACCEPTED') WITH CHECK (validation_status = 'ACCEPTED');
    """)


def downgrade() -> None:
    op.execute("DROP POLICY artifact_quarantine_cleanup ON artifacts")
    op.drop_index("ix_artifacts_quarantine_cleanup", table_name="artifacts")
    op.drop_column("artifacts", "quarantine_cleared_at")
    op.execute("""
        REVOKE SELECT (id, validation_status, size_bytes, sha256)
          ON artifacts FROM vaidya_quarantine_cleanup;
    """)
