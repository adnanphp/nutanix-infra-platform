"""Prism Central client abstraction: Mock and Real implementations."""
from abc import ABC, abstractmethod
from typing import List, Optional
from src.models import VmResponse, VmCreateRequest, PowerState


class PrismClientBase(ABC):
    @abstractmethod
    def list_vms(self) -> List[VmResponse]: ...

    @abstractmethod
    def get_vm(self, ext_id: str) -> Optional[VmResponse]: ...

    @abstractmethod
    def create_vm(self, req: VmCreateRequest) -> VmResponse: ...

    @abstractmethod
    def delete_vm(self, ext_id: str) -> bool: ...

    @abstractmethod
    def power_action(self, ext_id: str, action: str) -> Optional[VmResponse]: ...
