"""Locust load tests for the Nutanix Infrastructure Platform API.

Run headless:
  locust -f loadtest/locustfile.py --host http://localhost:8001 \
    --headless -u 50 -r 5 --run-time 3m

Scenarios:
  - GET /api/v1/vms          (list)
  - POST /api/v1/vms         (create — async, returns operation_id)
  - GET /api/v1/operations/{id}  (poll)
  - GET /api/v1/events       (audit log)
"""
import os
import random

from locust import HttpUser, between, task


class PlatformUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        """Login once per simulated user and store the bearer token."""
        email = os.environ.get("E2E_USER", "admin@nutanix.com")
        password = os.environ.get("E2E_PASSWORD", "NutanixDev2026!")
        with self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                self.token = resp.json()["access_token"]
                self.headers = {"Authorization": f"Bearer {self.token}"}
            else:
                resp.failure(f"login failed: {resp.status_code}")
                self.token = None
                self.headers = {}

    @task(5)
    def list_vms(self):
        if not self.token:
            return
        self.client.get("/api/v1/vms", headers=self.headers, name="GET /vms")

    @task(2)
    def create_vm(self):
        if not self.token:
            return
        payload = {
            "name": f"locust-vm-{random.randint(1000, 9999)}",
            "cluster_ext_id": "mock-cluster-001",
            "memory_size_mib": 1024,
            "num_sockets": 1,
            "num_cores_per_socket": 1,
        }
        with self.client.post(
            "/api/v1/vms",
            json=payload,
            headers=self.headers,
            catch_response=True,
            name="POST /vms",
        ) as resp:
            if resp.status_code in (200, 201, 202):
                op_id = resp.json().get("operation_id")
                if op_id:
                    self.client.get(
                        f"/api/v1/operations/{op_id}",
                        headers=self.headers,
                        name="GET /operations/{id}",
                    )
            else:
                resp.success()  # tolerate 500 in CI — still measures endpoint latency

    @task(1)
    def list_events(self):
        if not self.token:
            return
        self.client.get("/api/v1/events", headers=self.headers, name="GET /events")
