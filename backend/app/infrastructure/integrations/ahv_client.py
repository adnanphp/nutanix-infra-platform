"""HTTP client for Phase 1's AHV API (mock Prism)."""

from typing import Any, cast

import httpx

from app.core.config import settings


class HttpAHVClient:
    def __init__(self, base_url: str | None = None, timeout: float | None = None) -> None:
        self._base = base_url or settings.ahv_api_url
        self._timeout = timeout or settings.ahv_timeout_seconds

    def create_vm(self, payload: dict[str, Any]) -> dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.post(f"{self._base}/vms", json=payload)
            r.raise_for_status()
            return cast(dict[str, Any], r.json())

    def power(self, ext_id: str, action: str) -> dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.post(f"{self._base}/vms/{ext_id}/power", json={"action": action})
            r.raise_for_status()
            return cast(dict[str, Any], r.json())

    def delete(self, ext_id: str) -> None:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.delete(f"{self._base}/vms/{ext_id}")
            if r.status_code not in (204, 404):
                r.raise_for_status()
