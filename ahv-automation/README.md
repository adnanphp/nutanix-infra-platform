# Nutanix AHV Automation (Phase 1)

FastAPI service for AHV VM lifecycle management. **Default mode uses an in-memory mock** — no Nutanix cluster required.

## Quick start
```bash
docker compose up --build
curl http://localhost:8000/vms
Endpoints
Method	Path	Purpose
GET	/vms	List VMs
POST	/vms	Create VM
GET	/vms/{id}	VM detail
DELETE	/vms/{id}	Delete VM
POST	/vms/{id}/power	on / off / restart
Real cluster mode
Set PRISM_HOST, PRISM_PORT, PRISM_API_KEY (service-account API key only, Prism Central 2024.3+). Requires SDK v4.1+ for config.set_api_key().

What is mocked
All VM data is in-memory. No API calls leave the container. See src/prism/mock_client.py.

---

## ⚠️ Simulated vs. Real

**This Phase 1 implementation is fully mocked.** All VM data lives in
`src/prism/mock_client.py` (in-memory dict, seeded with `web-01` and `db-01`).
No API calls leave the container.

The `RealPrismClient` in `src/prism/real_client.py` is a **skeleton** — it
correctly wires API-key auth (`config.set_api_key()`, SDK v4.1+) but its
lifecycle methods raise `NotImplementedError` until a Nutanix lab cluster
is available.

To activate real mode:
```bash
export PRISM_HOST=10.0.0.1
export PRISM_PORT=9440
export PRISM_API_KEY=<service-account-key>
docker compose up --build
