"""Simulate a failure by deleting all VMs via the API.

This creates a "data loss" state that restore.py must recover from.
Measures the time from failure to service-unavailable (here: 0, since
API stays up but data is gone).
"""
import os
import sys
import requests

API_URL = os.environ.get("AHV_API_URL", "http://localhost:8000")


def main():
    vms = requests.get(f"{API_URL}/vms", timeout=10).json().get("data", [])
    for vm in vms:
        requests.delete(f"{API_URL}/vms/{vm['ext_id']}", timeout=10)
    remaining = requests.get(f"{API_URL}/vms", timeout=10).json().get("total", 0)
    if remaining != 0:
        raise RuntimeError(f"failure simulation incomplete: {remaining} VMs remain")
    print(f"FAILURE_SIMULATED=true (deleted {len(vms)} VMs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
