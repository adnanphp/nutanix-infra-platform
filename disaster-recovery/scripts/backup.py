"""Backup Phase 1 mock VM state to MinIO (S3-compatible).

Fetches /vms from ahv-api, serializes to JSON, uploads to MinIO.
Returns backup key and timestamp for RPO calculation.
"""
import os
import json
import sys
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


def ensure_bucket(s3):
    try:
        s3.head_bucket(Bucket=BUCKET)
    except Exception:
        s3.create_bucket(Bucket=BUCKET)
        print(f"created bucket: {BUCKET}")


def main():
    s3 = get_s3()
    ensure_bucket(s3)

    # Fetch current VM state from Phase 1 API
    r = requests.get(f"{API_URL}/vms", timeout=10)
    r.raise_for_status()
    payload = r.json()

    backup_time = datetime.now(timezone.utc)
    key = f"backups/{backup_time.strftime('%Y%m%dT%H%M%SZ')}.json"
    body = json.dumps(payload, indent=2).encode("utf-8")

    s3.put_object(Bucket=BUCKET, Key=key, Body=body,
                  ContentType="application/json",
                  Metadata={"backup-time": backup_time.isoformat(),
                            "vm-count": str(payload.get("total", 0))})

    print(f"backup uploaded: s3://{BUCKET}/{key} ({len(body)} bytes, "
          f"{payload.get('total', 0)} VMs)")
    # Print machine-readable line for CI capture
    print(f"BACKUP_KEY={key}")
    print(f"BACKUP_TIME={backup_time.isoformat()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
