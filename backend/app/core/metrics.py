"""Prometheus metrics for the backend.

RED metrics (Rate, Errors, Duration) for HTTP + Celery tasks,
plus circuit breaker state. Exposed via GET /metrics.
"""

from prometheus_client import Counter, Gauge, Histogram

# --- HTTP metrics (RED) ---
HTTP_REQUESTS_TOTAL = Counter(
    "backend_http_requests",
    "Total HTTP requests processed",
    ["method", "path", "status"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "backend_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

HTTP_REQUESTS_IN_FLIGHT = Gauge(
    "backend_http_requests_in_flight",
    "HTTP requests currently being processed",
)

# --- Business metrics ---
VM_OPERATIONS_TOTAL = Counter(
    "backend_vm_operations_total",
    "Total VM operations performed by the backend",
    ["action", "status"],
)

# --- Celery task metrics (RED for background jobs) ---
CELERY_TASK_TOTAL = Counter(
    "backend_celery_task",
    "Total Celery tasks executed",
    ["task_name", "status"],
)

CELERY_TASK_DURATION_SECONDS = Histogram(
    "backend_celery_task_duration_seconds",
    "Celery task execution duration in seconds",
    ["task_name"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0),
)

# --- Circuit breaker state ---
# 0 = CLOSED, 1 = HALF_OPEN, 2 = OPEN
CIRCUIT_BREAKER_STATE = Gauge(
    "backend_circuit_breaker_state",
    "Circuit breaker state (0=closed, 1=half_open, 2=open)",
    ["service"],
)
