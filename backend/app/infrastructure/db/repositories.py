"""SQLAlchemy implementation of the VMRepository port. Org-scoped queries."""

from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.domain.operation import Operation, OperationStatus
from app.domain.vm import VM, PowerState
from app.infrastructure.db.models import OperationModel, VMModel


def _to_domain(row: VMModel) -> VM:
    return VM(
        id=row.id,
        ext_id=row.ext_id,
        name=row.name,
        cluster_ext_id=row.cluster_ext_id,
        organization_id=row.organization_id,
        memory_size_mib=row.memory_size_mib,
        num_sockets=row.num_sockets,
        num_cores_per_socket=row.num_cores_per_socket,
        power_state=PowerState(row.power_state),
        created_at=row.created_at,
    )


def _to_orm(vm: VM) -> VMModel:
    return VMModel(
        ext_id=vm.ext_id or "",
        name=vm.name,
        cluster_ext_id=vm.cluster_ext_id,
        organization_id=vm.organization_id,
        memory_size_mib=vm.memory_size_mib,
        num_sockets=vm.num_sockets,
        num_cores_per_socket=vm.num_cores_per_socket,
        power_state=vm.power_state.value,
    )


def _operation_to_domain(row: OperationModel) -> Operation:
    return Operation(
        id=row.id,
        vm_ext_id=row.vm_ext_id,
        action=row.action,
        user_id=row.user_id,
        status=OperationStatus(row.status),
        message=row.message,
        result=row.result,
        idempotency_key=row.idempotency_key,
        started_at=row.started_at,
        finished_at=row.finished_at,
    )


class SqlVMRepository:
    """Concrete VMRepository backed by SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, vm: VM) -> VM:
        row = _to_orm(vm)
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _to_domain(row)

    def add_no_commit(self, vm: VM) -> VM:
        """Insert + flush only. Caller must commit via UnitOfWork."""
        row = _to_orm(vm)
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return _to_domain(row)

    def update(self, vm: VM) -> VM:
        if vm.id is None:
            raise ValueError("cannot update VM without id")
        row = self._session.get(VMModel, vm.id)
        if not row:
            raise ValueError(f"VM {vm.id} not found")
        row.name = vm.name
        row.memory_size_mib = vm.memory_size_mib
        row.num_sockets = vm.num_sockets
        row.num_cores_per_socket = vm.num_cores_per_socket
        row.power_state = vm.power_state.value
        self._session.commit()
        self._session.refresh(row)
        return _to_domain(row)

    def get_by_id(self, vm_id: int) -> VM | None:
        row = self._session.get(VMModel, vm_id)
        return _to_domain(row) if row else None

    def get_by_ext_id(self, ext_id: str) -> VM | None:
        row = self._session.execute(
            select(VMModel).where(VMModel.ext_id == ext_id)
        ).scalar_one_or_none()
        return _to_domain(row) if row else None

    def _apply_filters(
        self,
        stmt: Select[Any],
        organization_id: int | None,
        power_state: str | None,
        name_contains: str | None,
    ) -> Select[Any]:
        if organization_id is not None:
            stmt = stmt.where(VMModel.organization_id == organization_id)
        if power_state:
            stmt = stmt.where(VMModel.power_state == power_state)
        if name_contains:
            stmt = stmt.where(VMModel.name.ilike(f"%{name_contains}%"))
        return stmt

    def list_all(
        self,
        limit: int = 100,
        offset: int = 0,
        organization_id: int | None = None,
        power_state: str | None = None,
        name_contains: str | None = None,
    ) -> list[VM]:
        stmt = select(VMModel)
        stmt = self._apply_filters(stmt, organization_id, power_state, name_contains)
        stmt = stmt.order_by(VMModel.id.desc()).limit(limit).offset(offset)
        rows = self._session.execute(stmt).scalars().all()
        return [_to_domain(r) for r in rows]

    def count(
        self,
        organization_id: int | None = None,
        power_state: str | None = None,
        name_contains: str | None = None,
    ) -> int:
        stmt = select(func.count()).select_from(VMModel)
        stmt = self._apply_filters(stmt, organization_id, power_state, name_contains)
        return self._session.execute(stmt).scalar_one()

    def delete(self, vm_id: int) -> bool:
        row = self._session.get(VMModel, vm_id)
        if not row:
            return False
        self._session.delete(row)
        self._session.commit()
        return True


class SqlOperationRepository:
    """Concrete repository for Operation entities."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, op: Operation) -> Operation:
        row = OperationModel(
            vm_ext_id=op.vm_ext_id,
            action=op.action,
            user_id=op.user_id,
            status=op.status.value,
            message=op.message,
            result=op.result,
            idempotency_key=op.idempotency_key,
            started_at=op.started_at,
            finished_at=op.finished_at,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _operation_to_domain(row)

    def add_no_commit(self, op: Operation) -> Operation:
        """Insert + flush only. Caller must commit via UnitOfWork."""
        row = OperationModel(
            vm_ext_id=op.vm_ext_id,
            action=op.action,
            user_id=op.user_id,
            status=op.status.value,
            message=op.message,
            result=op.result,
            idempotency_key=op.idempotency_key,
            started_at=op.started_at,
            finished_at=op.finished_at,
        )
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return _operation_to_domain(row)

    def get_by_id(self, op_id: int) -> Operation | None:
        row = self._session.get(OperationModel, op_id)
        return _operation_to_domain(row) if row else None

    def update(self, op: Operation) -> Operation:
        if op.id is None:
            raise ValueError("cannot update operation without id")
        row = self._session.get(OperationModel, op.id)
        if not row:
            raise ValueError(f"operation {op.id} not found")
        row.status = op.status.value
        row.message = op.message
        row.result = op.result
        row.finished_at = op.finished_at
        if op.user_id is not None:
            row.user_id = op.user_id
        if op.vm_ext_id:
            row.vm_ext_id = op.vm_ext_id
        self._session.commit()
        self._session.refresh(row)
        return _operation_to_domain(row)

    def get_by_idempotency_key(self, user_id: int, idempotency_key: str) -> Operation | None:
        """Find an existing operation by (user_id, idempotency_key).

        Returns the operation if one exists for this user + key, else None.
        Used to deduplicate retried requests with the same idempotency key.
        """
        row = self._session.execute(
            select(OperationModel).where(
                OperationModel.user_id == user_id,
                OperationModel.idempotency_key == idempotency_key,
            )
        ).scalar_one_or_none()
        return _operation_to_domain(row) if row else None

    def list_for_vm(self, vm_ext_id: str, limit: int = 50) -> list[Operation]:
        rows = (
            self._session.execute(
                select(OperationModel)
                .where(OperationModel.vm_ext_id == vm_ext_id)
                .order_by(OperationModel.id.desc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
        return [_operation_to_domain(r) for r in rows]
