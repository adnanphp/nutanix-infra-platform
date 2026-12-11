"""Restore Phase 1 mock VM state from the latest backup in MinIO.

Clears existing VMs (via DELETE /vms/{id}), then recreates them from backup.
Measures restore duration for RTO calculation.
"""
import os
import json
import sys
import time
from datetime import datetime, timezone
import boto3
import requests

API_URL = os.environ.get("AHV_API_URL", "http://localhost:8000")
MINIO_ENDPOINT = os.environ.get("MINIO_ENDPOINT", "http://localhost:9000")
MINIO_ACCESS = os.environ.get("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET = os.environ.get("MINIO_SECRET_KEY", "minioadmin")
BUCKET = os.environ.get("BACKUP_BUCKET", "nutanix-backups")


def get_s3():
    return boto3.client(
        "s3",
        endpoint_url=MINIO_ENDPOINT,
        aws_access_key_id=MINIO_ACCESS,
        aws_secret_access_key=MINIO_SECRET,
        config=boto3.session.Config(signature_version="s3v4"),
    )


def latest_backup_key(s3):
    resp = s3.list_objects_v2(Bucket=BUCKET, Prefix="backups/")
    keys = sorted([o["Key"] for o in resp.get("Contents", [])])
    if not keys:
        raise RuntimeError("no backups found")
    return keys[-1]


def main():
    s3 = get_s3()
    key = latest_backup_key(s3)
    obj = s3.get_object(Bucket=BUCKET, Key=key)
    payload = json.loads(obj["Body"].read())
    vms = payload.get("data", [])
    print(f"restoring {len(vms)} VMs from s3://{BUCKET}/{key}")

    # Clear existing VMs
    existing = requests.get(f"{API_URL}/vms", timeout=10).json().get("data", [])
    for vm in existing:
        requests.delete(f"{API_URL}/vms/{vm['ext_id']}", timeout=10)
    print(f"deleted {len(existing)} existing VMs")

    # Restore from backup
    restore_start = time.monotonic()
    for vm in vms:
        body = {
            "name": vm["name"],
            "cluster_ext_id": vm.get("cluster_ext_id", "mock-cluster-001"),
            "memory_size_mib": vm.get("memory_size_mib", 1024),
            "num_sockets": vm.get("num_sockets", 1),
            "num_cores_per_socket": vm.get("num_cores_per_socket", 1),
        }
        r = requests.post(f"{API_URL}/vms", json=body, timeout=10)
        r.raise_for_status()

    # Verify restoration succeeded
    final = requests.get(f"{API_URL}/vms", timeout=10).json().get("total", 0)
    restore_elapsed = time.monotonic() - restore_start

    if final != len(vms):
        raise RuntimeError(f"restore verification failed: expected {len(vms)}, got {final}")

    print(f"RESTORE_SUCCESS=true")
    print(f"RESTORE_SECONDS={restore_elapsed:.3f}")
    print(f"VM_COUNT_RESTORED={final}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
