"""Isolate workspace roots and workspace creation retries."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workspace_creations",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.String(128), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("response", JSONB(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("user_id", "key", name=op.f("pk_workspace_creations")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_workspace_creations_user_id_users")
        ),
    )
    op.create_index("ix_workspace_creations_expires_at", "workspace_creations", ["expires_at"])
    op.execute("""
        GRANT SELECT, INSERT, UPDATE ON workspace_creations TO vaidya_app;
        ALTER TABLE workspace_creations ENABLE ROW LEVEL SECURITY;
        CREATE POLICY own_creation ON workspace_creations TO vaidya_app
          USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
          WITH CHECK (user_id = nullif(current_setting('app.user_id', true), '')::uuid);

        ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
        CREATE POLICY member_reads_workspace ON workspaces FOR SELECT TO vaidya_app
          USING (EXISTS (
            SELECT 1 FROM workspace_members AS member
            WHERE member.workspace_id = workspaces.id AND member.status = 'ACTIVE'
              AND member.user_id = nullif(current_setting('app.user_id', true), '')::uuid
          ));
        CREATE POLICY create_own_workspace ON workspaces FOR INSERT TO vaidya_app
          WITH CHECK (created_by = nullif(current_setting('app.user_id', true), '')::uuid
            AND id = nullif(current_setting('app.workspace_id', true), '')::uuid);
        CREATE POLICY edit_current_workspace ON workspaces FOR UPDATE TO vaidya_app
          USING (id = nullif(current_setting('app.workspace_id', true), '')::uuid)
          WITH CHECK (id = nullif(current_setting('app.workspace_id', true), '')::uuid);
    """)


def downgrade() -> None:
    op.execute("""
        DROP POLICY edit_current_workspace ON workspaces;
        DROP POLICY create_own_workspace ON workspaces;
        DROP POLICY member_reads_workspace ON workspaces;
        ALTER TABLE workspaces DISABLE ROW LEVEL SECURITY;
    """)
    op.drop_table("workspace_creations")
