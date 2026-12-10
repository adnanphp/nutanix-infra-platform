"""Prometheus exporter that polls the Phase 1 AHV API and exposes VM metrics.

Scrapes http://ahv-api:8000/vms every SCRAPE_INTERVAL seconds and converts
VM inventory into Prometheus gauges:
  - nutanix_vm_memory_mib{vm,name}      — memory per VM
  - nutanix_vm_power_state{vm,name}     — 1=ON, 0=OFF, -1=PAUSED
  - nutanix_vm_sockets{vm,name}         — socket count
  - nutanix_vm_cores_per_socket{vm,name}
  - nutanix_vm_count                    — total VM count
  - nutanix_exporter_up                 — 1 if last poll succeeded
"""
import os
import time
import logging
import requests
from prometheus_client import start_http_server, Gauge

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("nutanix-exporter")

API_URL = os.environ.get("AHV_API_URL", "http://ahv-api:8000")
SCRAPE_INTERVAL = int(os.environ.get("SCRAPE_INTERVAL", 15))
EXPORTER_PORT = int(os.environ.get("EXPORTER_PORT", 9101))

STATE_MAP = {"ON": 1, "OFF": 0, "PAUSED": -1}

G_MEMORY = Gauge("nutanix_vm_memory_mib", "VM memory in MiB", ["vm", "name"])
G_POWER  = Gauge("nutanix_vm_power_state", "VM power state (1=ON,0=OFF,-1=PAUSED)", ["vm", "name"])
G_SOCKETS = Gauge("nutanix_vm_sockets", "VM CPU sockets", ["vm", "name"])
G_CORES  = Gauge("nutanix_vm_cores_per_socket", "VM cores per socket", ["vm", "name"])
G_COUNT  = Gauge("nutanix_vm_count", "Total VM count")
G_UP     = Gauge("nutanix_exporter_up", "1 if last poll to AHV API succeeded")


def poll_once() -> None:
    try:
        r = requests.get(f"{API_URL}/vms", timeout=5)
        r.raise_for_status()
        payload = r.json()
    except Exception as e:
        log.warning("poll failed: %s", e)
        G_UP.set(0)
        return

    vms = payload.get("data", [])
    G_COUNT.set(len(vms))
    G_UP.set(1)

    # Clear previous label sets so deleted VMs disappear from metrics
    for g in (G_MEMORY, G_POWER, G_SOCKETS, G_CORES):
        g.clear()

    for vm in vms:
        labels = {"vm": vm["ext_id"], "name": vm["name"]}
        G_MEMORY.labels(**labels).set(vm["memory_size_mib"])
        G_POWER.labels(**labels).set(STATE_MAP.get(vm["power_state"], -1))
        G_SOCKETS.labels(**labels).set(vm["num_sockets"])
        G_CORES.labels(**labels).set(vm["num_cores_per_socket"])

    log.info("polled %d VMs", len(vms))


def main() -> None:
    log.info("starting exporter on :%d, polling %s every %ds",
             EXPORTER_PORT, API_URL, SCRAPE_INTERVAL)
    start_http_server(EXPORTER_PORT)
    while True:
        poll_once()
        time.sleep(SCRAPE_INTERVAL)


if __name__ == "__main__":
    main()
