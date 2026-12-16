"""OpenTelemetry SDK setup — traces + OTLP/HTTP export.

Called once at app startup. Configures:
- TracerProvider with service name resource
- OTLP/HTTP exporter (protobuf) — endpoint via OTEL_EXPORTER_OTLP_ENDPOINT
- BatchSpanProcessor (async export, non-blocking)

No-op when OTEL_ENABLED=false (default in tests).
"""

import logging
import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

log = logging.getLogger(__name__)

_initialized = False


def setup_telemetry() -> None:
    """Configure the global TracerProvider. Idempotent."""
    global _initialized
    if _initialized:
        return

    # Disabled by default — tests run without OTel overhead
    if os.environ.get("OTEL_ENABLED", "false").lower() != "true":
        log.info("OpenTelemetry disabled (OTEL_ENABLED != true)")
        return

    service_name = os.environ.get("OTEL_SERVICE_NAME", "nutanix-platform-backend")
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")

    resource = Resource(attributes={SERVICE_NAME: service_name})
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=f"{endpoint}/v1/traces")
    provider.add_span_processor(BatchSpanProcessor(exporter))

    trace.set_tracer_provider(provider)
    _initialized = True
    log.info(
        "OpenTelemetry enabled: service=%s endpoint=%s",
        service_name,
        endpoint,
    )


def get_tracer(name: str = "nutanix-platform-backend") -> trace.Tracer:
    """Get a tracer for manual spans."""
    return trace.get_tracer(name)
