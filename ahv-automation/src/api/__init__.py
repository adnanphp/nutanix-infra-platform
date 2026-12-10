"""FastAPI application exposing AHV VM lifecycle endpoints."""
import os
from fastapi import FastAPI, HTTPException
from src.models import VmCreateRequest, VmResponse, VmListResponse, PowerActionRequest
from src.prism.mock_client import MockPrismClient

app = FastAPI(title="Nutanix AHV Automation API", version="0.1.0")

# Swap to RealPrismClient when PRISM_HOST is set and SDK is installed.
if os.environ.get("PRISM_HOST"):
    from src.prism.real_client import RealPrismClient
    client = RealPrismClient()
else:
    client = MockPrismClient()


@app.get("/health")
def health():
    return {"status": "ok", "mode": "mock" if isinstance(client, MockPrismClient) else "real"}


@app.get("/vms", response_model=VmListResponse)
def list_vms():
    vms = client.list_vms()
    return VmListResponse(data=vms, total=len(vms))


@app.get("/vms/{ext_id}", response_model=VmResponse)
def get_vm(ext_id: str):
    vm = client.get_vm(ext_id)
    if not vm:
        raise HTTPException(404, "VM not found")
    return vm


@app.post("/vms", response_model=VmResponse, status_code=201)
def create_vm(req: VmCreateRequest):
    return client.create_vm(req)


@app.delete("/vms/{ext_id}", status_code=204)
def delete_vm(ext_id: str):
    if not client.delete_vm(ext_id):
        raise HTTPException(404, "VM not found")


@app.post("/vms/{ext_id}/power", response_model=VmResponse)
def power_action(ext_id: str, req: PowerActionRequest):
    vm = client.power_action(ext_id, req.action)
    if not vm:
        raise HTTPException(404, "VM not found")
    return vm
