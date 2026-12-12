"""SQLAlchemy ORM models. Kept separate from domain entities."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.db.base import Base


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
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    operations: Mapped[list["OperationModel"]] = relationship(
        back_populates="vm", cascade="all, delete-orphan"
    )


class OperationModel(Base):
    __tablename__ = "operations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vm_ext_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("vms.ext_id", ondelete="CASCADE"), index=True
    )
    action: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    message: Mapped[str] = mapped_column(String(512), default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    vm: Mapped[VMModel] = relationship(back_populates="operations")
