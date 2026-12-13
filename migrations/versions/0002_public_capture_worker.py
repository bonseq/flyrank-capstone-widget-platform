"""Public capture rate buckets and worker fencing.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("jobs", sa.Column("lock_token", sa.Uuid(), nullable=True))
    op.add_column("jobs", sa.Column("alerted_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_jobs_status_locked", "jobs", ["status", "locked_at"])
    op.create_table(
        "rate_buckets",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("window", sa.Integer(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_rate_buckets_expires", "rate_buckets", ["expires_at"])


def downgrade():
    op.drop_index("ix_rate_buckets_expires", table_name="rate_buckets")
    op.drop_table("rate_buckets")
    op.drop_index("ix_jobs_status_locked", table_name="jobs")
    op.drop_column("jobs", "alerted_at")
    op.drop_column("jobs", "lock_token")
