"""Root v1 router. New endpoint modules are included here each session."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/ping", tags=["meta"])
def ping() -> dict[str, str]:
    return {"pong": "v1"}
