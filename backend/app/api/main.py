"""FastAPI application factory."""

from fastapi import FastAPI

from app import __version__
from app.api.errors import register_error_handlers
from app.api.middleware import RequestIDMiddleware
from app.api.v1 import router as v1_router
from app.core.config import settings
from app.core.logging import configure_logging

configure_logging()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url=f"{settings.api_v1_prefix}/docs",
        redoc_url=None,
    )

    app.add_middleware(RequestIDMiddleware)
    register_error_handlers(app)
    app.include_router(v1_router, prefix=settings.api_v1_prefix)

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "module": "backend",
            "version": __version__,
            "environment": settings.environment,
        }

    return app


app = create_app()
