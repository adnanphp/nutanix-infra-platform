#!/usr/bin/env bash
# Full lifecycle demo — register → login → create VM → power → audit → delete.
#
# Prereqs:
#   - Phase 1 running at http://localhost:8000
#   - Backend running at http://localhost:8001
#   - PostgreSQL running
set -euo pipefail

API="${API:-http://localhost:8001}"
P1="${P1:-http://localhost:8000}"
EMAIL="demo-$(date +%s)@example.com"
PASSWORD="demopassword123"
ORG="DemoOrg-$(date +%s)"

say() { printf "\n=== %s ===\n" "$1"; }

say "Health"
curl -sf "$API/health" | python3 -m json.tool

say "Phase 1 upstream health"
curl -sf "$P1/health" | python3 -m json.tool

say "Register first user (creates org + admin)"
curl -sf -X POST "$API/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\",\"organization_name\":\"$ORG\",\"role\":\"admin\"}" \
  | python3 -m json.tool

say "Login — get token pair"
TOKENS=$(curl -sf -X POST "$API/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}")
ACCESS=$(echo "$TOKENS" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
echo "access_token: ${ACCESS:0:40}..."

say "GET /auth/me — who am I"
curl -sf "$API/api/v1/auth/me" \
  -H "Authorization: Bearer $ACCESS" | python3 -m json.tool

say "Create VM web-01"
curl -sf -X POST "$API/api/v1/vms" \
  -H "Authorization: Bearer $ACCESS" \
  -H "Content-Type: application/json" \
  -d '{"name":"web-01","cluster_ext_id":"mock-cluster-001","memory_size_mib":2048}' \
  | python3 -m json.tool

say "Create VM db-01"
curl -sf -X POST "$API/api/v1/vms" \
  -H "Authorization: Bearer $ACCESS" \
  -H "Content-Type: application/json" \
  -d '{"name":"db-01","cluster_ext_id":"mock-cluster-001","memory_size_mib":4096}' \
  | python3 -m json.tool

say "List VMs"
curl -sf "$API/api/v1/vms" \
  -H "Authorization: Bearer $ACCESS" | python3 -m json.tool

say "Power on web-01"
VM_ID=$(curl -sf "$API/api/v1/vms?name=web-01" -H "Authorization: Bearer $ACCESS" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['data'][0]['id'])")
curl -sf -X POST "$API/api/v1/vms/$VM_ID/power" \
  -H "Authorization: Bearer $ACCESS" \
  -H "Content-Type: application/json" -d '{"action":"on"}' \
  | python3 -m json.tool

say "Filter by power_state=ON"
curl -sf "$API/api/v1/vms?power_state=ON" \
  -H "Authorization: Bearer $ACCESS" | python3 -m json.tool

say "Audit trail — every action has a user_id"
curl -sf "$API/api/v1/vms/$VM_ID/operations" \
  -H "Authorization: Bearer $ACCESS" | python3 -m json.tool

say "Delete web-01"
curl -sf -X DELETE "$API/api/v1/vms/$VM_ID" \
  -H "Authorization: Bearer $ACCESS" -w "HTTP %{http_code}\n"

say "Delete didn't remove the audit trail — operations survive VM deletion"
curl -sf "$API/api/v1/vms/$VM_ID/operations" \
  -H "Authorization: Bearer $ACCESS" -w "\nHTTP %{http_code}\n" || true

say "Request ID echo"
curl -sf -H "X-Request-ID: my-trace-123" -H "Authorization: Bearer $ACCESS" \
  -D - "$API/api/v1/vms" -o /dev/null | grep -i x-request-id

say "Security headers"
curl -sf -I -H "Authorization: Bearer $ACCESS" "$API/health" 2>/dev/null \
  | grep -iE "x-content-type-options|x-frame-options|referrer-policy"

say "Error envelope (404)"
curl -s "$API/api/v1/vms/99999" \
  -H "Authorization: Bearer $ACCESS" | python3 -m json.tool

say "Unauthenticated request → 401"
curl -s "$API/api/v1/vms" | python3 -m json.tool

say "Prometheus metrics (backend_* lines)"
curl -sf "$API/metrics" | grep -E "^backend_" | head -10

echo
echo "Demo complete."
