"""SQLAlchemy ORM models. Kept separate from domain entities."""

from datetime import datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.db.base import Base


class OrganizationModel(Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    users: Mapped[list["UserModel"]] = relationship(back_populates="organization")
    vms: Mapped[list["VMModel"]] = relationship(back_populates="organization")


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    organization_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(16), default="viewer")
    full_name: Mapped[str] = mapped_column(String(255), default="")
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    organization: Mapped[OrganizationModel] = relationship(back_populates="users")


class VMModel(Base):
    __tablename__ = "vms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ext_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128), index=True)
    cluster_ext_id: Mapped[str] = mapped_column(String(64))
    memory_size_mib: Mapped[int] = mapped_column(Integer, default=1024)
    num_sockets: Mapped[int] = mapped_column(Integer, default=1)
    num_cores_per_socket: Mapped[int] = mapped_column(Integer, default=1)
    power_state: Mapped[str] = mapped_column(String(16), default="OFF")
    # Phase 7.4: every VM belongs to an organization. Not nullable — resources
    # without a tenant are meaningless in a multi-tenant system.
    organization_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    organization: Mapped[OrganizationModel] = relationship(back_populates="vms")


class OperationModel(Base):
    __tablename__ = "operations"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "idempotency_key", name="uq_operations_user_id_idempotency_key"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # vm_ext_id is a snapshot reference — not a FK. Audit records must
    # outlive the resource they describe (deleted VMs keep their delete
    # operation in the log). See ADR-005.
    vm_ext_id: Mapped[str] = mapped_column(String(64), index=True)
    # user_id: who performed the operation. Nullable for system-initiated
    # actions. ON DELETE SET NULL so deleting a user retains the audit record.
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    message: Mapped[str] = mapped_column(String(512), default="")
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    # idempotency_key: client-supplied deduplication key. Same key
    # + same org = same operation (even under concurrent requests).
    # Nullable — not all operations use idempotency.
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class OutboxEventModel(Base):
    """Durable event log — written in the same transaction as state changes.

    Events are recorded here atomically with the resource they describe.
    A separate publisher (Phase 8.5b) will poll unpublished events and
    publish them to a message broker. The partial index on unpublished
    rows makes that poll fast.
    """

    __tablename__ = "outbox_events"
    __table_args__ = (
        sa.Index(
            "ix_outbox_events_unpublished",
            "published_at",
            postgresql_where=sa.text("published_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(String(512), nullable=True)


class SagaModel(Base):
    """Saga persistence — one row per saga run."""

    __tablename__ = "sagas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    saga_type: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    context: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    steps: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    error: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
