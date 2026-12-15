#!/usr/bin/env bash
# End-to-end demo of the Phase 6 backend API.
# Prereqs:
#   - Phase 1 running at http://localhost:8000   (ahv-automation docker compose up)
#   - Backend running at http://localhost:8001  (./run-dev.sh)
#   - PostgreSQL running                         (docker compose -f docker-compose.backend.yml up -d postgres)
set -euo pipefail

API="${API:-http://localhost:8001}"
P1="${P1:-http://localhost:8000}"

say() { printf "\n=== %s ===\n" "$1"; }

say "Health"
curl -sf "$API/health" | python3 -m json.tool

say "Phase 1 upstream health"
curl -sf "$P1/health" | python3 -m json.tool

say "Create VM web-01"
curl -sf -X POST "$API/api/v1/vms" \
  -H "Content-Type: application/json" \
  -d '{"name":"web-01","cluster_ext_id":"mock-cluster-001","memory_size_mib":2048}' \
  | python3 -m json.tool

say "Create VM db-01"
curl -sf -X POST "$API/api/v1/vms" \
  -H "Content-Type: application/json" \
  -d '{"name":"db-01","cluster_ext_id":"mock-cluster-001","memory_size_mib":4096}' \
  | python3 -m json.tool

say "List VMs"
curl -sf "$API/api/v1/vms" | python3 -m json.tool

say "Power on web-01"
VM_ID=$(curl -sf "$API/api/v1/vms?name=web-01" | python3 -c "import sys,json; print(json.load(sys.stdin)['data'][0]['id'])")
curl -sf -X POST "$API/api/v1/vms/$VM_ID/power" \
  -H "Content-Type: application/json" -d '{"action":"on"}' \
  | python3 -m json.tool

say "Filter by power_state=ON"
curl -sf "$API/api/v1/vms?power_state=ON" | python3 -m json.tool

say "Delete web-01"
curl -sf -X DELETE "$API/api/v1/vms/$VM_ID" -w "HTTP %{http_code}\n"

say "Request ID echo (my-trace-123)"
curl -sf -H "X-Request-ID: my-trace-123" -D - "$API/api/v1/vms" -o /dev/null \
  | grep -i x-request-id

say "Error envelope (404)"
curl -s "$API/api/v1/vms/99999" | python3 -m json.tool

say "Prometheus metrics (first 20 lines)"
curl -sf "$API/metrics" | head -20

echo
echo "Demo complete."
