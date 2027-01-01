"""Create TTLE baseline and organizational identity tables."""
from alembic import op
import sqlalchemy as sa

revision = "20270101_0001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("tenants",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("name", sa.String(180), nullable=False),
        sa.Column("slug", sa.String(80), nullable=False, unique=True), sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("qr_identities",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("public_id", sa.String(80), nullable=False), sa.Column("subject_type", sa.String(40), nullable=False),
        sa.Column("subject_id", sa.String(80), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("issued_by", sa.String(80), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "public_id"))
    op.create_index("ix_qr_tenant_status", "qr_identities", ["tenant_id", "status"])
    op.create_table("operational_events",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("event_type", sa.String(80), nullable=False), sa.Column("subject_type", sa.String(40), nullable=False),
        sa.Column("subject_id", sa.String(80), nullable=False), sa.Column("actor_id", sa.String(80), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False), sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("idempotency_key", sa.String(120), nullable=False), sa.Column("correlation_id", sa.String(80)),
        sa.Column("payload", sa.JSON(), nullable=False), sa.Column("source", sa.String(40), nullable=False),
        sa.Column("provenance", sa.Text(), nullable=False), sa.UniqueConstraint("tenant_id", "idempotency_key"))
    op.create_index("ix_events_tenant_subject_time", "operational_events", ["tenant_id", "subject_id", "event_time"])
    op.create_table("tenant_settings",
        sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), primary_key=True),
        sa.Column("legal_name", sa.String(200)), sa.Column("logo_url", sa.String(500)),
        sa.Column("primary_color", sa.String(20), nullable=False, server_default="#111827"),
        sa.Column("secondary_color", sa.String(20), nullable=False, server_default="#D4AF37"),
        sa.Column("timezone", sa.String(80), nullable=False, server_default="UTC"),
        sa.Column("employee_portal_slug", sa.String(100), nullable=False, unique=True))
    op.create_table("org_units",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("parent_id", sa.String(36), sa.ForeignKey("org_units.id")), sa.Column("unit_type", sa.String(24), nullable=False),
        sa.Column("code", sa.String(40), nullable=False), sa.Column("name", sa.String(160), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.UniqueConstraint("tenant_id", "code"))
    op.create_index("ix_org_units_tenant_parent", "org_units", ["tenant_id", "parent_id"])
    op.create_table("employees",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("employee_number", sa.String(60), nullable=False), sa.Column("full_name", sa.String(180), nullable=False),
        sa.Column("email", sa.String(254), nullable=False), sa.Column("phone", sa.String(40)),
        sa.Column("org_unit_id", sa.String(36), sa.ForeignKey("org_units.id")), sa.Column("manager_id", sa.String(36), sa.ForeignKey("employees.id")),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "employee_number"))
    op.create_index("ix_employee_tenant_email", "employees", ["tenant_id", "email"])
    op.create_table("user_accounts",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("employee_id", sa.String(36), sa.ForeignKey("employees.id"), nullable=False, unique=True),
        sa.Column("email", sa.String(254), nullable=False), sa.Column("password_hash", sa.String(255)),
        sa.Column("status", sa.String(20), nullable=False, server_default="invited"), sa.Column("auth_provider", sa.String(20), nullable=False, server_default="local"),
        sa.Column("failed_login_count", sa.Integer(), nullable=False, server_default="0"), sa.Column("locked_until", sa.DateTime(timezone=True)),
        sa.Column("last_login_at", sa.DateTime(timezone=True)), sa.UniqueConstraint("tenant_id", "email"))
    op.create_table("roles",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("code", sa.String(60), nullable=False), sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.String(300)), sa.UniqueConstraint("tenant_id", "code"))
    op.create_table("role_assignments",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("user_accounts.id"), nullable=False),
        sa.Column("role_id", sa.String(36), sa.ForeignKey("roles.id"), nullable=False),
        sa.Column("scope_type", sa.String(20), nullable=False, server_default="tenant"), sa.Column("scope_id", sa.String(36)),
        sa.UniqueConstraint("account_id", "role_id", "scope_type", "scope_id"))
    op.create_table("activation_invites",
        sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("user_accounts.id"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True), sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True)))

def downgrade():
    op.drop_table("activation_invites")
    op.drop_table("role_assignments")
    op.drop_table("roles")
    op.drop_table("user_accounts")
    op.drop_index("ix_employee_tenant_email", table_name="employees")
    op.drop_table("employees")
    op.drop_index("ix_org_units_tenant_parent", table_name="org_units")
    op.drop_table("org_units")
    op.drop_table("tenant_settings")
    op.drop_index("ix_events_tenant_subject_time", table_name="operational_events")
    op.drop_table("operational_events")
    op.drop_index("ix_qr_tenant_status", table_name="qr_identities")
    op.drop_table("qr_identities")
    op.drop_table("tenants")
