"""In-memory fake of the Phase 1 AHV API. Used in unit tests — no network."""

import uuid
from typing import Any


class FakeAHVClient:
    def __init__(self) -> None:
        self._vms: dict[str, dict[str, Any]] = {}
        self.fail_create = False
        self.fail_power = False
        self.fail_delete = False

    def create_vm(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.fail_create:
            raise RuntimeError("fake AHV: create failed")
        ext_id = str(uuid.uuid4())
        vm = {
            "ext_id": ext_id,
            "name": payload.get("name", ""),
            "cluster_ext_id": payload.get("cluster_ext_id", ""),
            "memory_size_mib": payload.get("memory_size_mib", 1024),
            "num_sockets": payload.get("num_sockets", 1),
            "num_cores_per_socket": payload.get("num_cores_per_socket", 1),
            "power_state": "OFF",
        }
        self._vms[ext_id] = vm
        return vm

    def power(self, ext_id: str, action: str) -> dict[str, Any]:
        if self.fail_power:
            raise RuntimeError("fake AHV: power failed")
        vm = self._vms.get(ext_id)
        if not vm:
            raise RuntimeError(f"fake AHV: VM {ext_id} not found")
        new_state = {"on": "ON", "off": "OFF", "restart": "ON"}[action]
        vm["power_state"] = new_state
        return vm

    def delete(self, ext_id: str) -> None:
        if self.fail_delete:
            raise RuntimeError("fake AHV: delete failed")
        self._vms.pop(ext_id, None)
