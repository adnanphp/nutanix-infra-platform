"""VM HTTP routes. All endpoints require auth and are org-scoped.

Role matrix:
- POST   /vms               require_role(ADMIN, OPERATOR)
- GET    /vms               require_role(ADMIN, OPERATOR, VIEWER) — any authenticated user
- GET    /vms/{id}          any authenticated user
- POST   /vms/{id}/power    require_role(ADMIN, OPERATOR)
- DELETE /vms/{id}          require_role(ADMIN, OPERATOR)
- GET    /vms/{id}/operations  any authenticated user
"""

from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from app.api.v1.auth_deps import get_current_user, require_role
from app.api.v1.deps import get_vm_service
from app.api.v1.schemas.error import ErrorEnvelope
from app.api.v1.schemas.operation import AcceptedResponse
from app.api.v1.schemas.vm import (
    OperationListResponse,
    OperationResponse,
    PowerActionRequest,
    VMCreateRequest,
    VMListResponse,
    VMResponse,
)
from app.application.errors import UpstreamError, VMNotFoundError
from app.application.vm_service import VMService
from app.core.config import settings
from app.core.metrics import VM_OPERATIONS_TOTAL
from app.domain.operation import Operation, OperationAction, OperationStatus
from app.domain.user import Role, User
from app.worker.tasks import create_vm_task

router = APIRouter(prefix="/vms", tags=["vms"])

_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorEnvelope, "description": "VM not found"},
}
_UPSTREAM: dict[int | str, dict[str, Any]] = {
    502: {"model": ErrorEnvelope, "description": "AHV upstream failure"},
}
_VALIDATION: dict[int | str, dict[str, Any]] = {
    422: {"model": ErrorEnvelope, "description": "Validation error"},
}
_UNAUTH: dict[int | str, dict[str, Any]] = {
    401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
}
_FORBIDDEN: dict[int | str, dict[str, Any]] = {
    403: {"model": ErrorEnvelope, "description": "Role not permitted"},
}


@router.post(
    "",
    response_model=AcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Create a VM (async)",
    description=(
        "Enqueues a VM creation operation. Returns an operation handle; poll "
        "GET /api/v1/operations/{id} for status and result."
    ),
    responses={**_UNAUTH, **_FORBIDDEN, **_VALIDATION},
)
def create_vm(
    payload: VMCreateRequest,
    x_idempotency_key: str | None = Header(None, alias="X-Idempotency-Key"),
    service: VMService = Depends(get_vm_service),
    user: User = Depends(require_role(Role.ADMIN, Role.OPERATOR)),
) -> AcceptedResponse:
    # Validate domain rules before enqueueing — fail fast on bad input
    try:
        # Use the VM domain class for its validation side-effects
        from app.domain.vm import VM as _VM

        _VM(
            name=payload.name,
            cluster_ext_id=payload.cluster_ext_id,
            organization_id=user.organization_id,
            memory_size_mib=payload.memory_size_mib,
            num_sockets=payload.num_sockets,
            num_cores_per_socket=payload.num_cores_per_socket,
        )
    except ValueError as exc:
        VM_OPERATIONS_TOTAL.labels(action="create", status="validation_error").inc()
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Idempotency: if the caller sent X-Idempotency-Key, return the
    # existing operation handle without creating a new one.
    op_repo = service._ops
    if x_idempotency_key:
        # user.id is None only for unsaved users — authenticated users always have one
        assert user.id is not None  # nosec B101 — authenticated users always have an id
        existing = op_repo.get_by_idempotency_key(user.id, x_idempotency_key)
        if existing is not None:
            assert existing.id is not None  # nosec B101 — persisted operation always has an id
            return AcceptedResponse(
                operation_id=existing.id,
                status=existing.status.value,
                status_url=f"/api/v1/operations/{existing.id}",
            )

    # Write the pending Operation row with the request payload in `result`
    op = Operation(
        vm_ext_id="",
        action=OperationAction.CREATE.value,
        user_id=user.id,
        status=OperationStatus.PENDING,
        result={
            "name": payload.name,
            "cluster_ext_id": payload.cluster_ext_id,
            "organization_id": user.organization_id,
            "user_id": user.id,
            "memory_size_mib": payload.memory_size_mib,
            "num_sockets": payload.num_sockets,
            "num_cores_per_socket": payload.num_cores_per_socket,
        },
        idempotency_key=x_idempotency_key,
    )
    saved = op_repo.add(op)
    assert saved.id is not None  # nosec B101 — saved operation always has an id

    # Enqueue the worker task
    # In test environment, run the task synchronously so tests don't need a worker.
    # In dev/prod, enqueue for Celery.
    if settings.environment == "test":
        # Test mode: run the creation inline using the injected service
        # (the service uses fake repos in unit tests). This avoids touching
        # the real DB or Celery broker — which won't have credentials in tests.
        vm = service.create_vm(
            name=payload.name,
            cluster_ext_id=payload.cluster_ext_id,
            organization_id=user.organization_id,
            user_id=user.id,
            memory_size_mib=payload.memory_size_mib,
            num_sockets=payload.num_sockets,
            num_cores_per_socket=payload.num_cores_per_socket,
        )
        saved.vm_ext_id = vm.ext_id or ""
        saved.succeed(
            result={
                "id": vm.id,
                "ext_id": vm.ext_id,
                "name": vm.name,
                "cluster_ext_id": vm.cluster_ext_id,
                "organization_id": vm.organization_id,
                "memory_size_mib": vm.memory_size_mib,
                "num_sockets": vm.num_sockets,
                "num_cores_per_socket": vm.num_cores_per_socket,
                "power_state": vm.power_state.value,
                "created_at": vm.created_at.isoformat(),
            }
        )
        op_repo.update(saved)
    else:
        create_vm_task.delay(saved.id)
    VM_OPERATIONS_TOTAL.labels(action="create", status="enqueued").inc()

    return AcceptedResponse(
        operation_id=saved.id,
        status=saved.status.value,
        status_url=f"/api/v1/operations/{saved.id}",
    )


@router.get(
    "",
    response_model=VMListResponse,
    summary="List VMs in the caller's organization",
    description="Any authenticated user. Always scoped to the caller's org.",
    responses=_UNAUTH,
)
def list_vms(
    limit: int = Query(100, ge=1, le=500, description="Max items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    power_state: str | None = Query(
        None, pattern="^(ON|OFF|PAUSED)$", description="Filter by power state"
    ),
    name: str | None = Query(None, min_length=1, description="Filter by name substring"),
    service: VMService = Depends(get_vm_service),
    user: User = Depends(get_current_user),
) -> VMListResponse:
    vms, total = service.list_vms(
        organization_id=user.organization_id,
        limit=limit,
        offset=offset,
        power_state=power_state,
        name_contains=name,
    )
    return VMListResponse(
        data=[VMResponse.from_domain(v) for v in vms],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{vm_id}",
    response_model=VMResponse,
    summary="Get a VM by ID",
    description="Any authenticated user. Returns 404 for VMs outside the caller's org.",
    responses={**_UNAUTH, **_NOT_FOUND},
)
def get_vm(
    vm_id: int,
    service: VMService = Depends(get_vm_service),
    user: User = Depends(get_current_user),
) -> VMResponse:
    try:
        vm = service.get_vm(vm_id, organization_id=user.organization_id)
    except VMNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return VMResponse.from_domain(vm)


@router.post(
    "/{vm_id}/power",
    response_model=VMResponse,
    summary="Power a VM on, off, or restart",
    description="Requires ADMIN or OPERATOR role. Org-scoped.",
    responses={**_UNAUTH, **_FORBIDDEN, **_NOT_FOUND, **_UPSTREAM, **_VALIDATION},
)
def power_vm(
    vm_id: int,
    payload: PowerActionRequest,
    service: VMService = Depends(get_vm_service),
    user: User = Depends(require_role(Role.ADMIN, Role.OPERATOR)),
) -> VMResponse:
    try:
        vm = service.power_vm(
            vm_id, payload.action, organization_id=user.organization_id, user_id=user.id
        )
    except VMNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UpstreamError as exc:
        VM_OPERATIONS_TOTAL.labels(action=f"power:{payload.action}", status="upstream_error").inc()
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    VM_OPERATIONS_TOTAL.labels(action=f"power:{payload.action}", status="success").inc()
    return VMResponse.from_domain(vm)


@router.delete(
    "/{vm_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a VM",
    description="Requires ADMIN or OPERATOR role. Org-scoped.",
    responses={**_UNAUTH, **_FORBIDDEN, **_NOT_FOUND, **_UPSTREAM},
)
def delete_vm(
    vm_id: int,
    service: VMService = Depends(get_vm_service),
    user: User = Depends(require_role(Role.ADMIN, Role.OPERATOR)),
) -> None:
    try:
        service.delete_vm(vm_id, organization_id=user.organization_id, user_id=user.id)
    except VMNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    VM_OPERATIONS_TOTAL.labels(action="delete", status="success").inc()


@router.get(
    "/{vm_id}/operations",
    response_model=OperationListResponse,
    summary="Get operation history for a VM",
    description="Any authenticated user. Returns 404 for VMs outside the caller's org.",
    responses={**_UNAUTH, **_NOT_FOUND},
)
def list_operations(
    vm_id: int,
    service: VMService = Depends(get_vm_service),
    user: User = Depends(get_current_user),
) -> OperationListResponse:
    try:
        vm = service.get_vm(vm_id, organization_id=user.organization_id)
    except VMNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    ops = service.list_operations(vm.ext_id or "")
    return OperationListResponse(
        data=[OperationResponse.from_domain(o) for o in ops],
        total=len(ops),
    )
