"""Security headers middleware.

Adds defense-in-depth HTTP headers to every response:
- X-Content-Type-Options: nosniff — prevent MIME-type sniffing
- X-Frame-Options: DENY — prevent clickjacking
- Referrer-Policy: strict-origin-when-cross-origin
- Strict-Transport-Security: only when request came over HTTPS

Registered in app/api/main.py after RequestIDMiddleware.
"""

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)

        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")

        # HSTS only meaningful over HTTPS — skip for local dev unless
        # the request came through a TLS-terminating proxy
        forwarded_proto = request.headers.get("x-forwarded-proto", "").lower()
        if forwarded_proto == "https" or settings.environment == "production":
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )

        return response
