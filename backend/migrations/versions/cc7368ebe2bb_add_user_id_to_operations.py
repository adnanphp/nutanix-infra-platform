"""add user_id to operations

Revision ID: cc7368ebe2bb
Revises: d9baa2e88076
Create Date: 2026-12-15 19:05:52.122857

Adds operations.user_id: nullable FK to users.id, ON DELETE SET NULL.
System-initiated operations (future: cleanup, scheduled) have user_id=NULL.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "cc7368ebe2bb"
down_revision: str | None = "d9baa2e88076"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "operations",
        sa.Column("user_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "operations_user_id_fkey",
        "operations",
        "users",
        ["user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_operations_user_id", "operations", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_operations_user_id", table_name="operations")
    op.drop_constraint("operations_user_id_fkey", "operations", type_="foreignkey")
    op.drop_column("operations", "user_id")
