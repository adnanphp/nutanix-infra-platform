"""SagaService — builds and runs the VM provisioning saga."""

import logging
from typing import Any

from app.application.saga_orchestrator import SagaOrchestrator
from app.application.vm_service import VMService
from app.domain.saga import Saga, SagaStep

log = logging.getLogger(__name__)


class ProvisionVMSaga:
    """4-step VM provisioning saga with reverse-order compensation.

    Steps:
      1. create_vm     → compensate: delete_vm
      2. power_on      → compensate: power_off
      3. attach_meta   → compensate: remove_meta
      4. verify_ready  → (last step, no compensation)
    """

    def __init__(self, vm_service: VMService) -> None:
        self._vm = vm_service

    def build(self, organization_id: int, user_id: int, payload: dict[str, Any]) -> Saga:
        return Saga(
            saga_type="provision_vm",
            organization_id=organization_id,
            user_id=user_id,
            context={"payload": payload},
            steps=[
                SagaStep(name="create_vm", forward="create_vm", compensate="delete_vm"),
                SagaStep(name="power_on", forward="power_on", compensate="power_off"),
                SagaStep(name="attach_meta", forward="attach_meta", compensate="remove_meta"),
                SagaStep(name="verify_ready", forward="verify_ready"),
            ],
        )

    def orchestrator(self) -> SagaOrchestrator:
        return SagaOrchestrator(
            step_handlers={
                "create_vm": self._step_create,
                "power_on": self._step_power_on,
                "attach_meta": self._step_attach_meta,
                "verify_ready": self._step_verify,
            },
            compensation_handlers={
                "delete_vm": self._comp_delete,
                "power_off": self._comp_power_off,
                "remove_meta": self._comp_remove_meta,
            },
        )

    def _step_create(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["payload"]
        vm = self._vm.create_vm(
            name=p["name"],
            cluster_ext_id=p["cluster_ext_id"],
            organization_id=p["organization_id"],
            user_id=p.get("user_id"),
        )
        return {"vm_id": vm.id, "vm_ext_id": vm.ext_id}

    def _step_power_on(self, ctx: dict[str, Any]) -> dict[str, Any]:
        self._vm.power_vm(ctx["vm_id"], "on", organization_id=ctx["payload"]["organization_id"])
        return {"powered_on": True}

    def _step_attach_meta(self, ctx: dict[str, Any]) -> dict[str, Any]:
        # Simulated step — attach metadata/tags. Fails if payload says so.
        if ctx["payload"].get("fail_at") == "attach_meta":
            raise RuntimeError("simulated metadata attach failure")
        return {"metadata_attached": True}

    def _step_verify(self, ctx: dict[str, Any]) -> dict[str, Any]:
        if ctx["payload"].get("fail_at") == "verify_ready":
            raise RuntimeError("simulated verify failure")
        return {"ready": True}

    def _comp_delete(self, ctx: dict[str, Any], step_output: dict[str, Any]) -> None:
        vm_id = step_output.get("vm_id") or ctx.get("vm_id")
        if vm_id is not None:
            self._vm.delete_vm(vm_id, organization_id=ctx["payload"]["organization_id"])

    def _comp_power_off(self, ctx: dict[str, Any], step_output: dict[str, Any]) -> None:
        vm_id = ctx.get("vm_id")
        if vm_id is not None:
            self._vm.power_vm(vm_id, "off", organization_id=ctx["payload"]["organization_id"])

    def _comp_remove_meta(self, ctx: dict[str, Any], step_output: dict[str, Any]) -> None:
        # Best-effort — metadata is simulated, so nothing to undo.
        log.info("saga compensation: remove_meta (no-op for simulated step)")
