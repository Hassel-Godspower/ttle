"""Add revocable employee sessions."""
from alembic import op
import sqlalchemy as sa

revision = "20270101_0002"
down_revision = "20270101_0001"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("account_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("user_accounts.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)))
    op.create_index("ix_account_sessions_account", "account_sessions", ["account_id", "revoked_at"])

def downgrade():
    op.drop_index("ix_account_sessions_account", table_name="account_sessions")
    op.drop_table("account_sessions")
