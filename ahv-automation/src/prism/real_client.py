"""Real Prism Central client using Nutanix v4 Python SDK.

Requires: pip install ntnx-vmm-py-client ntnx-iam-py-client
Auth: API key only (service accounts). SDK v4.1+ supports config.set_api_key().
"""
import os
from typing import List, Optional
from src.prism import PrismClientBase
from src.models import VmResponse, VmCreateRequest, PowerState

try:
    import ntnx_vmm_py_client as vmm
    from ntnx_vmm_py_client import Configuration as VmmConfig, ApiClient as VmmApiClient
    from ntnx_vmm_py_client.api import VmApi
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False


class RealPrismClient(PrismClientBase):
    def __init__(self):
        if not SDK_AVAILABLE:
            raise RuntimeError("Nutanix VMM SDK not installed. "
                               "Use MockPrismClient for local development.")
        cfg = VmmConfig()
        cfg.host = os.environ["PRISM_HOST"]       # e.g. "10.0.0.1"
        cfg.port = int(os.environ.get("PRISM_PORT", 9440))
        cfg.verify_ssl = False                    # lab only
        cfg.set_api_key(os.environ["PRISM_API_KEY"])  # SDK v4.1+ [citation:6]
        self._api = VmApi(VmmApiClient(configuration=cfg))

    def list_vms(self) -> List[VmResponse]:
        # SDK method names vary by version; this is the v4.2 shape.
        resp = self._api.list_vms()
        out = []
        for item in getattr(resp, "data", []) or []:
            out.append(VmResponse(
                ext_id=item.ext_id, name=item.name,
                power_state=PowerState(str(item.power_state)),
                memory_size_mib=item.memory_size_bytes // (1024 * 1024),
                num_sockets=item.num_sockets or 1,
                num_cores_per_socket=item.num_cores_per_socket or 1,
            ))
        return out

    # Stub remaining methods until a real lab is available.
    def get_vm(self, ext_id: str) -> Optional[VmResponse]:
        raise NotImplementedError("Implement against live Prism Central")

    def create_vm(self, req: VmCreateRequest) -> VmResponse:
        raise NotImplementedError("Implement against live Prism Central")

    def delete_vm(self, ext_id: str) -> bool:
        raise NotImplementedError("Implement against live Prism Central")

    def power_action(self, ext_id: str, action: str) -> Optional[VmResponse]:
        raise NotImplementedError("Implement against live Prism Central")
