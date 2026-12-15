"""Request ID + Prometheus metrics middleware."""

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.metrics import (
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUESTS_IN_FLIGHT,
    HTTP_REQUESTS_TOTAL,
)

log = logging.getLogger(__name__)

# Endpoints to skip in metrics (avoid noise from probes)
METRICS_EXCLUDED_PATHS = {"/metrics", "/health"}


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        req_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = req_id

        # Skip metrics for excluded paths
        skip_metrics = request.url.path in METRICS_EXCLUDED_PATHS

        if not skip_metrics:
            HTTP_REQUESTS_IN_FLIGHT.inc()
        start = time.perf_counter()

        try:
            response = await call_next(request)
        finally:
            duration = time.perf_counter() - start
            if not skip_metrics:
                HTTP_REQUESTS_IN_FLIGHT.dec()
                # Use route template if available (e.g. /api/v1/vms/{vm_id})
                route = request.scope.get("route")
                path_label = route.path if route else request.url.path
                HTTP_REQUESTS_TOTAL.labels(
                    method=request.method,
                    path=path_label,
                    status=str(response.status_code) if "response" in locals() else "500",
                ).inc()
                HTTP_REQUEST_DURATION_SECONDS.labels(
                    method=request.method,
                    path=path_label,
                ).observe(duration)

        response.headers["X-Request-ID"] = req_id
        log.info("request completed", extra={"request_id": req_id})
        return response
