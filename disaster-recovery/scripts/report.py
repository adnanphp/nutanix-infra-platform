"""Generate an HTML disaster-recovery report with measured RTO and RPO."""
import os
import sys
import json
from datetime import datetime, timezone

RESTORE_SECONDS = float(os.environ.get("RESTORE_SECONDS", "0"))
BACKUP_TIME = os.environ.get("BACKUP_TIME", "")
FAILURE_TIME = datetime.now(timezone.utc).isoformat()
VM_COUNT = os.environ.get("VM_COUNT_RESTORED", "0")
OUTPUT = os.environ.get("REPORT_OUTPUT", "disaster-recovery/reports/dr-report.html")
RTO_THRESHOLD = float(os.environ.get("RTO_THRESHOLD_SECONDS", "60"))


def compute_rpo():
    """RPO = gap between backup time and failure time."""
    if not BACKUP_TIME:
        return None
    backup = datetime.fromisoformat(BACKUP_TIME.replace("Z", "+00:00"))
    failure = datetime.fromisoformat(FAILURE_TIME.replace("Z", "+00:00"))
    return (failure - backup).total_seconds()


def main():
    rpo = compute_rpo()
    rto_ok = RESTORE_SECONDS <= RTO_THRESHOLD
    rpo_ok = rpo is not None and rpo <= RTO_THRESHOLD * 2  # RPO threshold: 2× RTO

    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<title>Disaster Recovery Report</title>
<style>
body {{ font-family: -apple-system, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 20px; }}
.metric {{ display: inline-block; margin: 10px 20px 10px 0; padding: 16px 24px; border-radius: 8px; }}
.ok {{ background: #d4edda; color: #155724; }}
.fail {{ background: #f8d7da; color: #721c24; }}
table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
td, th {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
</style></head><body>
<h1>Disaster Recovery Test Report</h1>
<p>Generated: {datetime.now(timezone.utc).isoformat()}</p>

<div class="metric {'ok' if rto_ok else 'fail'}">
  <div style="font-size: 12px;">RTO (Recovery Time)</div>
  <div style="font-size: 28px; font-weight: bold;">{RESTORE_SECONDS:.2f}s</div>
  <div style="font-size: 12px;">threshold: {RTO_THRESHOLD}s — {'PASS' if rto_ok else 'FAIL'}</div>
</div>

<div class="metric {'ok' if rpo_ok else 'fail'}">
  <div style="font-size: 12px;">RPO (Data Loss Window)</div>
  <div style="font-size: 28px; font-weight: bold;">{f'{rpo:.1f}s' if rpo is not None else 'N/A'}</div>
  <div style="font-size: 12px;">threshold: {RTO_THRESHOLD * 2}s — {'PASS' if rpo_ok else 'FAIL'}</div>
</div>

<h2>Test Details</h2>
<table>
<tr><th>Metric</th><th>Value</th></tr>
<tr><td>VMs restored</td><td>{VM_COUNT}</td></tr>
<tr><td>Backup time</td><td>{BACKUP_TIME or 'N/A'}</td></tr>
<tr><td>Failure time</td><td>{FAILURE_TIME}</td></tr>
<tr><td>Restore duration</td><td>{RESTORE_SECONDS:.3f}s</td></tr>
<tr><td>RTO threshold</td><td>{RTO_THRESHOLD}s</td></tr>
<tr><td>Result</td><td><strong>{'PASS' if (rto_ok and rpo_ok) else 'FAIL'}</strong></td></tr>
</table>

<p><em>RTO = time from restore start to verified healthy state. RPO = gap between last backup and simulated failure.</em></p>
</body></html>"""

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w") as f:
        f.write(html)
    print(f"report written: {OUTPUT}")
    print(f"RTO_OK={rto_ok}")
    print(f"RPO_OK={rpo_ok}")
    return 0 if (rto_ok and rpo_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
