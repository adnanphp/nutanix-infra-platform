"""VM HTTP routes. Thin — all business logic lives in VMService."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.v1.deps import get_vm_service
from app.api.v1.schemas.error import ErrorEnvelope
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
from app.core.metrics import VM_OPERATIONS_TOTAL

router = APIRouter(prefix="/vms", tags=["vms"])

_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorEnvelope, "description": "VM not found"}
}
_UPSTREAM: dict[int | str, dict[str, Any]] = {
    502: {"model": ErrorEnvelope, "description": "AHV upstream failure"}
}
_VALIDATION: dict[int | str, dict[str, Any]] = {
    422: {"model": ErrorEnvelope, "description": "Validation error"}
}


@router.post(
    "",
    response_model=VMResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a VM",
    description="Creates a VM via the Phase 1 AHV API and persists its state in PostgreSQL.",
    responses={**_UPSTREAM, **_VALIDATION},
)
def create_vm(
    payload: VMCreateRequest,
    service: VMService = Depends(get_vm_service),
) -> VMResponse:
    try:
        vm = service.create_vm(
            name=payload.name,
            cluster_ext_id=payload.cluster_ext_id,
            memory_size_mib=payload.memory_size_mib,
            num_sockets=payload.num_sockets,
            num_cores_per_socket=payload.num_cores_per_socket,
        )
    except UpstreamError as exc:
        VM_OPERATIONS_TOTAL.labels(action="create", status="upstream_error").inc()
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        VM_OPERATIONS_TOTAL.labels(action="create", status="validation_error").inc()
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    VM_OPERATIONS_TOTAL.labels(action="create", status="success").inc()
    return VMResponse.from_domain(vm)


@router.get(
    "",
    response_model=VMListResponse,
    summary="List VMs",
    description="Lists VMs with optional filtering by power state and name substring.",
)
def list_vms(
    limit: int = Query(100, ge=1, le=500, description="Max items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    power_state: str | None = Query(
        None, pattern="^(ON|OFF|PAUSED)$", description="Filter by power state"
    ),
    name: str | None = Query(None, min_length=1, description="Filter by name substring"),
    service: VMService = Depends(get_vm_service),
) -> VMListResponse:
    vms, total = service.list_vms(
        limit=limit, offset=offset, power_state=power_state, name_contains=name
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
    responses=_NOT_FOUND,
)
def get_vm(vm_id: int, service: VMService = Depends(get_vm_service)) -> VMResponse:
    try:
        vm = service.get_vm(vm_id)
    except VMNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return VMResponse.from_domain(vm)


@router.post(
    "/{vm_id}/power",
    response_model=VMResponse,
    summary="Power a VM on, off, or restart",
    description="Calls Phase 1's AHV power endpoint and persists the new power state.",
    responses={**_NOT_FOUND, **_UPSTREAM, **_VALIDATION},
)
def power_vm(
    vm_id: int,
    payload: PowerActionRequest,
    service: VMService = Depends(get_vm_service),
) -> VMResponse:
    try:
        vm = service.power_vm(vm_id, payload.action)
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
    responses={**_NOT_FOUND, **_UPSTREAM},
)
def delete_vm(vm_id: int, service: VMService = Depends(get_vm_service)) -> None:
    try:
        service.delete_vm(vm_id)
    except VMNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    VM_OPERATIONS_TOTAL.labels(action="delete", status="success").inc()


@router.get(
    "/{vm_id}/operations",
    response_model=OperationListResponse,
    summary="Get operation history for a VM",
    responses=_NOT_FOUND,
)
def list_operations(
    vm_id: int,
    service: VMService = Depends(get_vm_service),
) -> OperationListResponse:
    vm = service.get_vm(vm_id)
    ops = [o for o in service.list_operations() if o.vm_ext_id == vm.ext_id]
    return OperationListResponse(
        data=[OperationResponse.from_domain(o) for o in ops],
        total=len(ops),
    )
