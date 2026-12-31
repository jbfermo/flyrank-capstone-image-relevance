"""idempotency keys are unique per tenant"""
from alembic import op

revision = "b7c1tenantkeys"
down_revision = "02a9c454eede"

NAMES = {"uq": "%(table_name)s_%(column_0_name)s_key"}  # PostgreSQL's default name


def upgrade():
    with op.batch_alter_table("jobs", naming_convention=NAMES) as batch:
        batch.drop_constraint("jobs_idempotency_key_key", type_="unique")
        batch.create_unique_constraint("uq_jobs_tenant_key", ["tenant_id", "idempotency_key"])


def downgrade():
    with op.batch_alter_table("jobs") as batch:
        batch.drop_constraint("uq_jobs_tenant_key", type_="unique")
        batch.create_unique_constraint("jobs_idempotency_key_key", ["idempotency_key"])
