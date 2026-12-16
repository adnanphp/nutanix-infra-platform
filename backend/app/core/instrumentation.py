"""Auto-instrumentation setup for FastAPI, SQLAlchemy, httpx.

Called after setup_telemetry(). Each instrumentor is guarded — if the
package isn't installed, it logs and continues (graceful degradation).
"""

import logging

from fastapi import FastAPI

log = logging.getLogger(__name__)


def instrument_app(app: FastAPI) -> None:
    """Instrument FastAPI app + SQLAlchemy engine + httpx client."""
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(app)
        log.info("FastAPI instrumented")
    except ImportError:
        log.warning("FastAPI instrumentation not installed")

    try:
        from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor

        from app.infrastructure.db.session import engine

        SQLAlchemyInstrumentor().instrument(engine=engine)
        log.info("SQLAlchemy instrumented")
    except ImportError:
        log.warning("SQLAlchemy instrumentation not installed")

    try:
        from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

        HTTPXClientInstrumentor().instrument()
        log.info("httpx instrumented")
    except ImportError:
        log.warning("httpx instrumentation not installed")
