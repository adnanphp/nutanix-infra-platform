"""Operations endpoints — poll for async job status."""

from fastapi import APIRouter, Depends, HTTPException

from app.api.v1.auth_deps import get_current_user
from app.api.v1.deps import get_operation_repo, get_user_repo
from app.api.v1.schemas.error import ErrorEnvelope
from app.api.v1.schemas.operation import OperationStatusResponse
from app.application.ports_auth import UserRepository
from app.domain.ports import OperationRepository
from app.domain.user import User

router = APIRouter(prefix="/operations", tags=["operations"])


@router.get(
    "/{operation_id}",
    response_model=OperationStatusResponse,
    summary="Get operation status",
    description=(
        "Poll for the status of an async operation. Returns 404 for "
        "operations in other organizations or for unknown IDs."
    ),
    responses={
        401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
        404: {"model": ErrorEnvelope, "description": "Operation not found"},
    },
)
def get_operation(
    operation_id: int,
    op_repo: OperationRepository = Depends(get_operation_repo),
    user_repo: UserRepository = Depends(get_user_repo),
    user: User = Depends(get_current_user),
) -> OperationStatusResponse:
    op = op_repo.get_by_id(operation_id)
    if op is None:
        raise HTTPException(status_code=404, detail=f"Operation {operation_id} not found")

    # Tenant isolation: operation.user_id must belong to caller's org
    if op.user_id is not None:
        op_user = user_repo.get_by_id(op.user_id)
        if op_user is None or op_user.organization_id != user.organization_id:
            raise HTTPException(status_code=404, detail=f"Operation {operation_id} not found")

    return OperationStatusResponse.from_domain(op)
