"""FastAPI application factory."""

from fastapi import FastAPI

from app import __version__
from app.api.errors import register_error_handlers
from app.api.metrics import metrics_endpoint
from app.api.middleware import RequestIDMiddleware
from app.api.security_headers import SecurityHeadersMiddleware
from app.api.v1 import router as v1_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.core.telemetry import setup_telemetry

configure_logging()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "Backend API for the Nutanix Infrastructure Management Platform. "
            "Manages AHV VM lifecycle through a clean-architecture service layer "
            "backed by PostgreSQL. Consumes the Phase 1 AHV automation API as "
            "the upstream Prism adapter."
        ),
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url=f"{settings.api_v1_prefix}/docs",
        redoc_url=None,
        openapi_tags=[
            {"name": "meta", "description": "Health and version endpoints."},
            {
                "name": "auth",
                "description": "Authentication: register, login, refresh, and current-user lookup. "
                "Issues JWT access tokens (30 min) and refresh tokens (7 days).",
            },
            {
                "name": "vms",
                "description": "Nutanix AHV VM lifecycle management. "
                "All write operations call the Phase 1 AHV API upstream and "
                "persist the resulting state in PostgreSQL.",
            },
        ],
    )

    app.add_middleware(SecurityHeadersMiddleware)
    setup_telemetry()  # no-op unless OTEL_ENABLED=true

    app.add_middleware(RequestIDMiddleware)
    register_error_handlers(app)

    # Prometheus metrics endpoint (outside /api/v1 — conventional path)
    app.add_route("/metrics", metrics_endpoint, methods=["GET"], include_in_schema=False)

    app.include_router(v1_router, prefix=settings.api_v1_prefix)

    from app.core.instrumentation import instrument_app

    instrument_app(app)

    @app.get("/health", tags=["meta"], summary="Service health check")
    def health() -> dict[str, str]:
        """Lightweight liveness check. Does not touch the database."""
        return {
            "status": "ok",
            "module": "backend",
            "version": __version__,
            "environment": settings.environment,
        }

    return app


app = create_app()
