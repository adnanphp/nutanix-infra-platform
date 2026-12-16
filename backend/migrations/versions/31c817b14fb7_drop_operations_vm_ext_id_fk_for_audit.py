"""drop operations.vm_ext_id FK for audit

Revision ID: 31c817b14fb7
Revises: cc7368ebe2bb
Create Date: 2026-12-16

Audit records must outlive the VM they describe. Dropping the FK from
operations.vm_ext_id -> vms.ext_id so delete operations persist after
the VM is removed. vm_ext_id becomes a snapshot reference (indexed).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "31c817b14fb7"
down_revision: str | None = "cc7368ebe2bb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(
        "operations_vm_ext_id_fkey", "operations", type_="foreignkey"
    )


def downgrade() -> None:
    op.create_foreign_key(
        "operations_vm_ext_id_fkey",
        "operations",
        "vms",
        ["vm_ext_id"],
        ["ext_id"],
        ondelete="CASCADE",
    )
