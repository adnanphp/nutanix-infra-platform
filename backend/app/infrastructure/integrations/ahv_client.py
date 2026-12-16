"""HTTP client for Phase 1's AHV API (mock Prism).

Wrapped with a circuit breaker — when AHV is unhealthy, calls fail fast
with CircuitOpenError instead of waiting for timeouts.
"""

from typing import Any, cast

import httpx

from app.application.circuit_breaker import CircuitBreaker
from app.core.config import settings

# Module-level breaker — shared across all requests in this process.
# One breaker per downstream dependency.
ahv_circuit = CircuitBreaker(
    service="ahv-api",
    failure_threshold=5,
    cooldown_seconds=30.0,
)


class HttpAHVClient:
    def __init__(self, base_url: str | None = None, timeout: float | None = None) -> None:
        self._base = base_url or settings.ahv_api_url
        self._timeout = timeout or settings.ahv_timeout_seconds

    def create_vm(self, payload: dict[str, Any]) -> dict[str, Any]:
        return ahv_circuit.call(self._create_vm_impl, payload)

    def _create_vm_impl(self, payload: dict[str, Any]) -> dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.post(f"{self._base}/vms", json=payload)
            r.raise_for_status()
            return cast(dict[str, Any], r.json())

    def power(self, ext_id: str, action: str) -> dict[str, Any]:
        return ahv_circuit.call(self._power_impl, ext_id, action)

    def _power_impl(self, ext_id: str, action: str) -> dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.post(f"{self._base}/vms/{ext_id}/power", json={"action": action})
            r.raise_for_status()
            return cast(dict[str, Any], r.json())

    def delete(self, ext_id: str) -> None:
        ahv_circuit.call(self._delete_impl, ext_id)

    def _delete_impl(self, ext_id: str) -> None:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.delete(f"{self._base}/vms/{ext_id}")
            if r.status_code not in (204, 404):
                r.raise_for_status()
