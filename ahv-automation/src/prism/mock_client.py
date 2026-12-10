"""In-memory mock Prism client — no Nutanix hardware required.
Swap for RealPrismClient when a lab is available.
"""
import uuid
from typing import List, Optional, Dict
from src.prism import PrismClientBase
from src.models import VmResponse, VmCreateRequest, PowerState


class MockPrismClient(PrismClientBase):
    def __init__(self):
        self._vms: Dict[str, VmResponse] = {}
        # Seed two VMs so the dashboard has data immediately
        for name in ("web-01", "db-01"):
            self.create_vm(VmCreateRequest(
                name=name, cluster_ext_id="mock-cluster-001",
                memory_size_mib=2048, num_sockets=2,
            ))

    def list_vms(self) -> List[VmResponse]:
        return list(self._vms.values())

    def get_vm(self, ext_id: str) -> Optional[VmResponse]:
        return self._vms.get(ext_id)

    def create_vm(self, req: VmCreateRequest) -> VmResponse:
        ext_id = str(uuid.uuid4())
        vm = VmResponse(
            ext_id=ext_id, name=req.name, description=req.description,
            power_state=PowerState.OFF,
            memory_size_mib=req.memory_size_mib,
            num_sockets=req.num_sockets,
            num_cores_per_socket=req.num_cores_per_socket,
            cluster_ext_id=req.cluster_ext_id,
        )
        self._vms[ext_id] = vm
        return vm

    def delete_vm(self, ext_id: str) -> bool:
        return self._vms.pop(ext_id, None) is not None

    def power_action(self, ext_id: str, action: str) -> Optional[VmResponse]:
        vm = self._vms.get(ext_id)
        if not vm:
            return None
        if action == "on":
            vm.power_state = PowerState.ON
        elif action == "off":
            vm.power_state = PowerState.OFF
        elif action == "restart":
            vm.power_state = PowerState.ON
        return vm
