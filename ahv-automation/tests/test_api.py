import pytest
from fastapi.testclient import TestClient
from src.api import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["mode"] == "mock"

def test_list_seeded_vms():
    r = client.get("/vms")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 2
    names = [v["name"] for v in data["data"]]
    assert "web-01" in names and "db-01" in names

def test_create_then_get_vm():
    payload = {"name": "test-vm", "cluster_ext_id": "mock-cluster-001",
               "memory_size_mib": 1024, "num_sockets": 1, "num_cores_per_socket": 2}
    r = client.post("/vms", json=payload)
    assert r.status_code == 201
    vm = r.json()
    assert vm["power_state"] == "OFF"

    r2 = client.get(f"/vms/{vm['ext_id']}")
    assert r2.status_code == 200
    assert r2.json()["name"] == "test-vm"

def test_power_on():
    r = client.post("/vms", json={"name": "power-test", "cluster_ext_id": "c1"})
    ext_id = r.json()["ext_id"]
    r2 = client.post(f"/vms/{ext_id}/power", json={"action": "on"})
    assert r2.status_code == 200
    assert r2.json()["power_state"] == "ON"

def test_delete_vm():
    r = client.post("/vms", json={"name": "delete-me", "cluster_ext_id": "c1"})
    ext_id = r.json()["ext_id"]
    assert client.delete(f"/vms/{ext_id}").status_code == 204
    assert client.get(f"/vms/{ext_id}").status_code == 404
