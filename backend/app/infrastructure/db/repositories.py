"""SQLAlchemy implementation of the VMRepository port."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.operation import Operation
from app.domain.vm import VM, PowerState
from app.infrastructure.db.models import OperationModel, VMModel


def _to_domain(row: VMModel) -> VM:
    return VM(
        id=row.id,
        ext_id=row.ext_id,
        name=row.name,
        cluster_ext_id=row.cluster_ext_id,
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
        memory_size_mib=vm.memory_size_mib,
        num_sockets=vm.num_sockets,
        num_cores_per_socket=vm.num_cores_per_socket,
        power_state=vm.power_state.value,
    )


def _operation_to_domain(row: OperationModel) -> Operation:
    from app.domain.operation import OperationStatus

    return Operation(
        id=row.id,
        vm_ext_id=row.vm_ext_id,
        action=row.action,
        status=OperationStatus(row.status),
        message=row.message,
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

    def get_by_id(self, vm_id: int) -> VM | None:
        row = self._session.get(VMModel, vm_id)
        return _to_domain(row) if row else None

    def get_by_ext_id(self, ext_id: str) -> VM | None:
        row = self._session.execute(
            select(VMModel).where(VMModel.ext_id == ext_id)
        ).scalar_one_or_none()
        return _to_domain(row) if row else None

    def list_all(self, limit: int = 100, offset: int = 0) -> list[VM]:
        rows = (
            self._session.execute(
                select(VMModel).order_by(VMModel.id.desc()).limit(limit).offset(offset)
            )
            .scalars()
            .all()
        )
        return [_to_domain(r) for r in rows]

    def count(self) -> int:
        return self._session.execute(select(func.count()).select_from(VMModel)).scalar_one()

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
            status=op.status.value,
            message=op.message,
            started_at=op.started_at,
            finished_at=op.finished_at,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _operation_to_domain(row)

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
