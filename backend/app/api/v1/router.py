"""Meta endpoints (health-related). Business routers are separate modules."""

from fastapi import APIRouter

router = APIRouter(tags=["meta"])


@router.get("/ping")
def ping() -> dict[str, str]:
    return {"pong": "v1"}
