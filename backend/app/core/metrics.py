"""Prometheus metrics for the backend.

Exposed via the /metrics endpoint. Scraped by Prometheus (see
monitoring/prometheus/prometheus.yml after session 6.7).
"""

from prometheus_client import Counter, Gauge, Histogram

# Request metrics — labeled by method, path (template), status code
HTTP_REQUESTS_TOTAL = Counter(
    "backend_http_requests_total",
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

# Business metrics — derived from the VM domain
VM_OPERATIONS_TOTAL = Counter(
    "backend_vm_operations_total",
    "Total VM operations performed by the backend",
    ["action", "status"],
)
