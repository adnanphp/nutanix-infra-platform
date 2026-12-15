"""VM HTTP routes. Thin — all business logic lives in VMService."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.v1.deps import get_vm_service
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

router = APIRouter(prefix="/vms", tags=["vms"])


@router.post("", response_model=VMResponse, status_code=201)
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
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return VMResponse.from_domain(vm)


@router.get("", response_model=VMListResponse)
def list_vms(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    power_state: str | None = Query(None, pattern="^(ON|OFF|PAUSED)$"),
    name: str | None = Query(None, min_length=1),
    service: VMService = Depends(get_vm_service),
) -> VMListResponse:
    vms, total = service.list_vms(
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


@router.get("/{vm_id}", response_model=VMResponse)
def get_vm(vm_id: int, service: VMService = Depends(get_vm_service)) -> VMResponse:
    try:
        vm = service.get_vm(vm_id)
    except VMNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return VMResponse.from_domain(vm)


@router.post("/{vm_id}/power", response_model=VMResponse)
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
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return VMResponse.from_domain(vm)


@router.delete("/{vm_id}", status_code=204)
def delete_vm(vm_id: int, service: VMService = Depends(get_vm_service)) -> None:
    try:
        service.delete_vm(vm_id)
    except VMNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/{vm_id}/operations", response_model=OperationListResponse)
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
